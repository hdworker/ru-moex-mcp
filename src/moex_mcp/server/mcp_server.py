"""FastMCP server entry point for moex-mcp.

Run with::

    # stdio transport (default — for embedding into Vibe-Trading's MCP registry)
    python -m moex_mcp.server.mcp_server

    # HTTP transport (for development / curl testing)
    python -m moex_mcp.server.mcp_server --transport http --port 8002

The server exposes the MOEX ISS / ALGOPACK surface (read-only) through ~21
thin tools grouped by scope:

* meta — engine / market / board discovery (3 tools, no broker call)
* market — market-wide ALGOPACK feeds (10 tools)
* ticker — per-instrument ALGOPACK feeds (10 tools)
* calendar — production calendar (1 tool)
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from fastmcp import FastMCP

from moex_mcp import __version__
from moex_mcp.server.tools_calendar import register_calendar_tools
from moex_mcp.server.tools_market import register_market_tools
from moex_mcp.server.tools_meta import register_meta_tools
from moex_mcp.server.tools_ticker import register_ticker_tools

logger = logging.getLogger("moex_mcp")


def build_server() -> FastMCP:
    """Construct the FastMCP server with all 24 tools registered."""
    mcp = FastMCP(
        name="moex-mcp",
        version=__version__,
        instructions=(
            "Moscow Exchange (MOEX) ISS + ALGOPACK MCP server. Read-only — no "
            "write endpoints, no mandate gate. Public ISS endpoints (engines, "
            "markets, security master, ticker info) work without credentials. "
            "ALGOPACK endpoints (candles, marketdata, orderbook, trades, "
            "tradestats, orderstats, obstats, futoi, hi2, alerts) require a "
            "Bearer token in the ``MOEXALGO_TOKEN`` env var (scope "
            "``iss_algopack``). All tools return JSON strings: either "
            "``{\"ok\": true, ...}`` or ``{\"ok\": false, \"kind\": <auth|rate_limit|"
            "transport|broker|internal>, \"error\": <msg>}``. Errors carry a "
            "``kind`` so the caller can branch on the failure mode."
        ),
        lifespan=None,
    )
    register_meta_tools(mcp)
    register_market_tools(mcp)
    register_ticker_tools(mcp)
    register_calendar_tools(mcp)
    return mcp


def _setup_logging() -> None:
    level = os.getenv("MOEX_MCP_LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        stream=sys.stderr,
    )


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="moex-mcp",
        description="MOEX ISS / ALGOPACK MCP server for Vibe-Trading.",
    )
    parser.add_argument(
        "--transport", choices=["stdio", "http", "sse", "streamable-http"],
        default="stdio", help="MCP transport (default: stdio).",
    )
    parser.add_argument(
        "--host", default=os.getenv("MOEX_MCP_HOST", "127.0.0.1"),
        help="HTTP host (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port", type=int, default=int(os.getenv("MOEX_MCP_PORT", "8002")),
        help="HTTP port (default: 8002).",
    )
    parser.add_argument(
        "--show-banner", action="store_true",
        default=os.getenv("MOEX_MCP_SHOW_BANNER", "false").lower() in {"1", "true"},
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Process entry point for the ``moex-mcp`` console script."""
    _setup_logging()
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    logger.info(
        "moex-mcp v%s starting (transport=%s host=%s port=%d)",
        __version__, args.transport, args.host, args.port,
    )

    mcp = build_server()
    if args.transport == "stdio":
        mcp.run(transport="stdio", show_banner=args.show_banner)
        return

    transport = "http" if args.transport == "streamable-http" else args.transport
    mcp.run(
        transport=transport,  # type: ignore[arg-type]
        show_banner=args.show_banner,
        host=args.host,
        port=args.port,
    )


if __name__ == "__main__":
    main()
