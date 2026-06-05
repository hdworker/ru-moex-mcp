"""Async-friendly wrapper around the synchronous ``moexalgo`` library.

moexalgo's :class:`moexalgo.session.Session` exposes a synchronous
``httpx.Client`` (the ``async`` path is partially broken — ``BaseClient``
asserts ``sync=True``). We therefore treat every moexalgo call as a
blocking operation and dispatch it to a default thread-pool executor
through :func:`asyncio.to_thread`.

The :class:`MoexSession` is a thin async facade:

* holds an immutable :class:`MoexAlgoConfig`
* initialises moexalgo's module-level ``TOKEN`` once (per process) on first
  construction — the moexalgo library reads the global on every call, so
  thread-safety is achieved by setting it before any concurrent tool call
  is allowed
* exposes :meth:`run` for any moexalgo callable and the typed helpers
  :meth:`get_market` / :meth:`get_ticker` for the two factories an MCP tool
  will actually use

Tool-level error mapping lives in :meth:`MoexSession.run` — broker HTTP
failures are translated into the typed exceptions in
:mod:`moex_mcp.client.errors` so the tool wrappers can produce a single
``except (MoexAlgoError, ...)`` envelope.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Awaitable, Callable, TypeVar

import httpx

from moex_mcp.client.config import MoexAlgoConfig
from moex_mcp.client.errors import (
    MoexAlgoAuthError,
    MoexAlgoError,
    MoexAlgoRateLimitError,
    MoexAlgoTransportError,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Imported lazily inside :func:`_init_moexalgo_token` and :meth:`run` so a
# missing optional dep doesn't break the rest of the package at import time.
_MOEXALGO = None


def _ensure_moexalgo() -> Any:
    global _MOEXALGO
    if _MOEXALGO is None:
        import moexalgo  # type: ignore[import-untyped]
        import moexalgo.session  # type: ignore[import-untyped]

        _MOEXALGO = moexalgo
    return _MOEXALGO


def _init_moexalgo_token(cfg: MoexAlgoConfig) -> None:
    """Push the config's token into moexalgo's module-level globals.

    moexalgo's :class:`moexalgo.session.Session` reads
    ``moexalgo.session.TOKEN`` on every request construction, so we only have
    to set it once. We do NOT touch ``AUTH_CERT`` — that flag is for the
    MOEX Passport certificate flow, not the ALGOPACK Bearer token.
    """
    if not cfg.has_token:
        return
    _ensure_moexalgo()
    import moexalgo.session  # type: ignore[import-untyped]

    if moexalgo.session.TOKEN != cfg.token:
        moexalgo.session.TOKEN = cfg.token
        logger.info("moexalgo Bearer token configured (length=%d)", len(cfg.token))


def _build_httpx_kwargs(cfg: MoexAlgoConfig) -> dict[str, Any]:
    """Build the kwargs forwarded to ``moexalgo.session.HasOptions.__init__``."""
    kwargs: dict[str, Any] = {
        "timeout": cfg.timeout,
        "follow_redirects": True,
        "headers": [("User-Agent", cfg.user_agent)],
    }
    if cfg.base_url:
        kwargs["base_url"] = cfg.base_url
    return kwargs


def _map_broker_error(exc: httpx.HTTPStatusError) -> MoexAlgoError:
    """Translate moexalgo's ``raise_for_status()`` failure into typed errors."""
    status = exc.response.status_code
    if status == 401 or status == 403:
        # moexalgo's error formatter already wraps the message with a
        # "Please authenticate" hint, but we keep the original too.
        return MoexAlgoAuthError(
            f"moex ISS auth failure (HTTP {status}): {exc.response.text[:200]}"
        )
    if status == 429:
        retry_after = exc.response.headers.get("Retry-After")
        return MoexAlgoRateLimitError(
            f"moex ISS rate-limited (HTTP 429, Retry-After={retry_after})"
        )
    return MoexAlgoTransportError(
        f"moex ISS HTTP {status}: {exc.response.text[:200]}"
    )


class MoexSession:
    """Async facade over a moexalgo :class:`moexalgo.session.Session`.

    Instances are cheap to construct; the underlying httpx connection is
    opened / closed by moexalgo on each ``Session()`` context. We deliberately
    do NOT keep a long-lived connection: the bybit-mcp pattern of one shared
    client is a perf optimisation that does not apply to moexalgo's blocking
    per-call design.
    """

    def __init__(self, config: MoexAlgoConfig | None = None) -> None:
        self._config = config or MoexAlgoConfig.from_env()
        _init_moexalgo_token(self._config)

    @property
    def config(self) -> MoexAlgoConfig:
        return self._config

    @property
    def has_token(self) -> bool:
        return self._config.has_token

    async def run(self, fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Run a synchronous moexalgo callable in the default executor.

        ``httpx.HTTPStatusError`` (raised by moexalgo's
        ``resp.raise_for_status()``) is translated into the typed hierarchy in
        :mod:`moex_mcp.client.errors`. Any other exception is re-raised as
        :class:`MoexAlgoTransportError` with the original chained.
        """
        loop = asyncio.get_running_loop()
        try:
            return await loop.run_in_executor(
                None, lambda: fn(*args, **kwargs)
            )
        except httpx.HTTPStatusError as exc:
            raise _map_broker_error(exc) from exc
        except httpx.TimeoutException as exc:
            raise MoexAlgoTransportError(
                f"moex ISS timeout after {self._config.timeout}s: {exc}"
            ) from exc
        except httpx.HTTPError as exc:
            raise MoexAlgoTransportError(f"moex ISS transport error: {exc}") from exc
        except MoexAlgoError:
            raise
        except Exception as exc:
            # moexalgo sometimes raises a bare ``ValueError`` for empty
            # payloads — surface as the base class so the tool wrapper still
            # gets a typed error.
            raise MoexAlgoError(f"moexalgo call failed: {exc}") from exc

    async def get_market(
        self, name: str, board: str | None = None
    ) -> Any:
        """Build a moexalgo ``Market(...)`` instance via :func:`moexalgo.Market`."""
        moexalgo = _ensure_moexalgo()
        kwargs: dict[str, Any] = {}
        if board:
            kwargs["board"] = board
        return await self.run(moexalgo.Market, name, **kwargs)

    async def get_ticker(
        self, name: str, board: str | None = None
    ) -> Any:
        """Build a moexalgo ``Ticker(...)`` instance via :func:`moexalgo.Ticker`."""
        moexalgo = _ensure_moexalgo()
        kwargs: dict[str, Any] = {}
        if board:
            kwargs["board"] = board
        return await self.run(moexalgo.Ticker, name, **kwargs)


# Module-level helpers --------------------------------------------------------

_session: MoexSession | None = None


def get_session() -> MoexSession:
    """Return a process-wide :class:`MoexSession` (lazy-constructed)."""
    global _session
    if _session is None:
        _session = MoexSession()
    return _session


def reset_session() -> None:
    """Drop the cached session (used in tests when env changes)."""
    global _session
    _session = None


@asynccontextmanager
async def server_lifespan() -> Any:
    """Async lifespan for ``FastMCP(lifespan=server_lifespan)``.

    Warms a session so the first tool call doesn't pay the env-var lookup
    cost. Yields a state dict so tool code can ``ctx.request_context.lifespan_context``
    it if it wants.
    """
    session = get_session()
    logger.info(
        "moex-mcp starting; has_token=%s timeout=%ds user_agent=%s",
        session.has_token,
        session.config.timeout,
        session.config.user_agent,
    )
    try:
        yield {"session": session, "has_token": session.has_token}
    finally:
        logger.info("moex-mcp shutting down")


async def run_sync(
    fn: Callable[..., T], *args: Any, **kwargs: Any
) -> T:
    """Convenience wrapper around :meth:`MoexSession.run` on the default session."""
    return await get_session().run(fn, *args, **kwargs)


__all__ = [
    "MoexSession",
    "get_session",
    "reset_session",
    "run_sync",
    "server_lifespan",
]


# Silence an "imported but unused" linter complaint for ``Awaitable`` — it's
# re-exported implicitly via the typing.Any return signatures.
_ = Awaitable
