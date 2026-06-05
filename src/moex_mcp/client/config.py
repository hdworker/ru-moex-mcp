"""Typed configuration for the moexalgo wrapper.

The :class:`MoexAlgoConfig` is the single source of truth for the ALGOPACK
Bearer token, the per-request timeout, and the User-Agent. It is created from
``MOEXALGO_TOKEN`` / ``MOEX_HTTP_TIMEOUT`` / ``MOEX_USER_AGENT`` env vars
(via :func:`from_env`) and stashed on the global ``moexalgo.session`` module
the first time a :class:`MoexSession` is built — moexalgo reads the global
``TOKEN`` from its session module on every request, so we must set it once per
process and never mutate it from concurrent tool calls.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MoexAlgoConfig:
    """Immutable client configuration.

    Attributes:
        token: ALGOPACK Bearer token. Empty = public ISS only (ALGOPACK
            endpoints will return HTTP 403 from the broker, surfaced as
            :class:`MoexAlgoAuthError`).
        timeout: Per-request timeout in seconds (passed to moexalgo's
            synchronous ``httpx.Client``).
        user_agent: HTTP User-Agent header. We override the default
            ``python-httpx/moexalgo`` to identify moex-mcp in the broker's logs.
        base_url: ISS base URL (advanced / testnet override).
    """

    token: str = ""
    timeout: int = 300
    user_agent: str = "moex-mcp/0.1.0"
    base_url: str = ""

    @property
    def has_token(self) -> bool:
        return bool(self.token.strip())

    @classmethod
    def from_env(cls) -> "MoexAlgoConfig":
        """Build a config from environment variables.

        Honors ``MOEXALGO_TOKEN`` / ``MOEXALGO_BASE_URL`` (the names moexalgo's
        docs use) and the ``MOEX_*`` aliases for consistency with the rest of
        the moex-mcp env surface.

        If neither ``MOEXALGO_TOKEN`` nor any other var is set, we attempt to
        load a ``.env`` file from the current working directory (or its
        parents) via :mod:`python_dotenv`. This is a dev-ergonomics
        nicety — production deployments should set the env vars explicitly.
        """
        # Auto-load .env when nothing's set (idempotent and silent if missing).
        if not os.getenv("MOEXALGO_TOKEN"):
            try:
                from dotenv import load_dotenv  # type: ignore[import-untyped]

                load_dotenv(override=False)
            except ImportError:
                pass

        token = (
            os.getenv("MOEXALGO_TOKEN", "").strip()
            or os.getenv("MOEX_TOKEN", "").strip()
        )
        timeout_raw = os.getenv("MOEX_HTTP_TIMEOUT", "300").strip() or "300"
        base_url = (
            os.getenv("MOEXALGO_BASE_URL", "").strip()
            or os.getenv("MOEX_BASE_URL", "").strip()
        )
        user_agent = (
            os.getenv("MOEX_USER_AGENT", "").strip() or "moex-mcp/0.1.0"
        )
        try:
            timeout = int(timeout_raw)
        except ValueError:
            logger.warning(
                "MOEX_HTTP_TIMEOUT=%r is not an integer; falling back to 300",
                timeout_raw,
            )
            timeout = 300
        return cls(
            token=token,
            timeout=timeout,
            user_agent=user_agent,
            base_url=base_url,
        )
