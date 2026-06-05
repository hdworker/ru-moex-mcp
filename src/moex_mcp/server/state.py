"""Server-wide Moex session state.

A single :class:`MoexSession` is constructed lazily on first tool call and
re-used for the server lifetime. The :func:`get_session` helper is what tool
modules import; the optional :func:`server_lifespan` wires it into FastMCP's
lifespan context for early warm-up.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from moex_mcp.client.session import MoexSession, get_session

logger = logging.getLogger(__name__)

__all__ = ["get_session", "server_lifespan", "MoexSession"]


@asynccontextmanager
async def server_lifespan() -> AsyncIterator[dict[str, Any]]:
    """Async lifespan for ``FastMCP(lifespan=server_lifespan)``.

    Warms the shared session so the first tool call doesn't pay env-var
    lookup / token-init cost.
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
