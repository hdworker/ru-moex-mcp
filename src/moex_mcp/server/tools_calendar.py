"""Calendar tools — ISS datashop / extra-market endpoints.

moexalgo's :mod:`moexalgo.features.extramarket` exposes the ``calendar`` mixin
through the market factories. We keep a single tool that takes a market alias
and returns its calendar.
"""

from __future__ import annotations

from fastmcp import FastMCP

from moex_mcp.client import df_to_records, resolve_market
from moex_mcp.client.errors import MoexAlgoError
from moex_mcp.client.session import get_session
from moex_mcp.server.envelopes import _err, _ok


def register_calendar_tools(mcp: FastMCP) -> None:
    """Register calendar / extra-market read tools on the given FastMCP server."""

    @mcp.tool(
        name="moex_get_calendar",
        description=(
            "Production-calendar / datashop events for a given market. "
            "Wraps moexalgo's ``ExtraMarketMixin.calendar`` for the requested "
            "market. ALGOPACK scope required for most rows."
        ),
    )
    async def moex_get_calendar(market: str = "shares", board: str | None = None) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            calendar = getattr(m, "calendar", None)
            if calendar is None:
                return _ok(
                    {
                        "market": market_name,
                        "board": board,
                        "calendar": [],
                        "note": "no calendar mixin on this market",
                    }
                )
            df = await session.run(calendar)
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "calendar": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_calendar")


__all__ = ["register_calendar_tools"]
