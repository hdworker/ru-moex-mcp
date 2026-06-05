"""Market-level tools — operate on a whole MOEX market (e.g. all EQ shares).

Each tool is a thin async wrapper around the corresponding moexalgo
``Market`` method (``tickers()`` / ``candles()`` / ``trades()`` / etc).
Tool arguments are kept short and human-readable; the LLM-facing surface
doesn't expose moexalgo's ``*fields`` or ``offset``/``latest`` pagination
flags yet (they can be added without breaking the shape).
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastmcp import FastMCP

from moex_mcp.client import df_to_records, resolve_market
from moex_mcp.client.errors import MoexAlgoError
from moex_mcp.client.models import Period
from moex_mcp.client.session import get_session
from moex_mcp.server.envelopes import _err, _ok


def _date_arg(d: str | date | None) -> str | None:
    """Coerce a date arg to moexalgo's expected ISO string (``"YYYY-MM-DD"``)."""
    if d is None or d == "":
        return None
    if isinstance(d, date):
        return d.isoformat()
    return str(d).strip() or None


def register_market_tools(mcp: FastMCP) -> None:
    """Register market-level read tools on the given FastMCP server."""

    @mcp.tool(
        name="moex_list_securities",
        description=(
            "List every security on a given market (e.g. all EQ shares, all "
            "FO futures, all FX currency pairs). Returns the full moexalgo "
            "``tickers()`` payload as a JSON list of records. ALGOPACK scope "
            "required.\n\n"
            "**IMPORTANT — fields format:** ``fields`` must be a JSON array of "
            "strings (e.g. ``[\"SECID\", \"SHORTNAME\", \"LOTSIZE\"]``), NOT a "
            "JSON-encoded string. Pass ``null`` or omit for all fields.\n\n"
            "**Examples:**\n"
            "- ``moex_list_securities(market=\"EQ\", fields=[\"SECID\", \"SHORTNAME\"])`` "
            "→ secid + name for all shares\n"
            "- ``moex_list_securities(market=\"FO\")`` → all fields for all futures"
        ),
    )
    async def moex_list_securities(
        market: str = "EQ",
        board: str | None = None,
        fields: list[str] | None = None,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {"native": True}
            if fields:
                kwargs["fields"] = tuple(fields)
            df = await session.run(lambda: m.tickers(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "securities": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_list_securities")

    @mcp.tool(
        name="moex_get_market_candles",
        description=(
            "Two latest minute-candles for every instrument in a market "
            "(moexalgo ``Market.candles()``). Useful for a market-wide "
            "snapshot; for a per-instrument history use ``moex_get_ticker_candles``. "
            "ALGOPACK scope required."
        ),
    )
    async def moex_get_market_candles(market: str = "EQ", board: str | None = None) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            df = await session.run(lambda: m.candles(native=True))
            return _ok(
                {"market": market_name, "board": board, "candles": df_to_records(df)}
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_candles")

    @mcp.tool(
        name="moex_get_market_marketdata",
        description=(
            "Current statistical snapshot for every instrument in a market "
            "(moexalgo ``Market.marketdata()``). Pass ``fields`` to limit "
            "columns; omit for all. ALGOPACK scope required.\n\n"
            "**IMPORTANT — fields format:** ``fields`` must be a JSON array of "
            "strings (e.g. ``[\"SECID\", \"LAST\", \"VOLTODAY\", \"VALTODAY\"]``), "
            "NOT a JSON-encoded string. Pass ``null`` or omit for all columns.\n\n"
            "**Common fields:** ``SECID``, ``LAST``, ``WAPRICE``, ``VOLTODAY``, "
            "``VALTODAY``, ``NUMTRADES``, ``LASTCHANGE``, ``LASTCHANGEPRCNT``, "
            "``OPEN``, ``HIGH``, ``LOW``, ``BID``, ``OFFER``.\n\n"
            "**Examples:**\n"
            "- ``moex_get_market_marketdata(market=\"EQ\", fields=[\"SECID\", \"VALTODAY\", \"VOLTODAY\", \"LAST\"])`` "
            "→ top columns only\n"
            "- ``moex_get_market_marketdata(market=\"EQ\")`` → all columns (large response)"
        ),
    )
    async def moex_get_market_marketdata(
        market: str = "EQ",
        board: str | None = None,
        fields: list[str] | None = None,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            if fields:
                df = await session.run(
                    lambda: m.marketdata(*fields, native=True)
                )
            else:
                df = await session.run(lambda: m.marketdata(native=True))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "fields": list(fields) if fields else None,
                    "rows": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_marketdata")

    @mcp.tool(
        name="moex_get_market_trades",
        description=(
            "Latest public trades across an entire market (moexalgo "
            "``Market.trades()``). ALGOPACK scope required."
        ),
    )
    async def moex_get_market_trades(
        market: str = "EQ",
        board: str | None = None,
        tradeno: int | None = None,
        recno: int | None = None,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {"native": True}
            if tradeno is not None:
                kwargs["tradeno"] = tradeno
            if recno is not None:
                kwargs["recno"] = recno
            df = await session.run(lambda: m.trades(**kwargs))
            return _ok(
                {"market": market_name, "board": board, "trades": df_to_records(df)}
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_trades")

    @mcp.tool(
        name="moex_get_market_tradestats",
        description=(
            "TradeStats metrics calculated on the trade flow for an entire "
            "market (moexalgo ``Market.tradestats()``). ``date`` defaults to "
            "today; pass ``latest=true`` to get the most recent snapshot. "
            "ALGOPACK scope required.\n\n"
            "**Date format:** ``date`` must be ``\"YYYY-MM-DD\"`` (e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_market_tradestats(
        market: str = "EQ",
        board: str | None = None,
        date: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            d = _date_arg(date)
            if d is not None:
                kwargs["date"] = d
            df = await session.run(lambda: m.tradestats(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "date": d,
                    "latest": latest,
                    "tradestats": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_tradestats")

    @mcp.tool(
        name="moex_get_market_orderstats",
        description=(
            "OrderStats metrics calculated on the order flow for an entire "
            "market (moexalgo ``Market.orderstats()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``date`` must be ``\"YYYY-MM-DD\"`` (e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_market_orderstats(
        market: str = "EQ",
        board: str | None = None,
        date: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            d = _date_arg(date)
            if d is not None:
                kwargs["date"] = d
            df = await session.run(lambda: m.orderstats(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "date": d,
                    "latest": latest,
                    "orderstats": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_orderstats")

    @mcp.tool(
        name="moex_get_market_obstats",
        description=(
            "ObStats metrics calculated on the order book for an entire market "
            "(moexalgo ``Market.obstats()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``date`` must be ``\"YYYY-MM-DD\"`` (e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_market_obstats(
        market: str = "EQ",
        board: str | None = None,
        date: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            d = _date_arg(date)
            if d is not None:
                kwargs["date"] = d
            df = await session.run(lambda: m.obstats(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "date": d,
                    "latest": latest,
                    "obstats": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_obstats")

    @mcp.tool(
        name="moex_get_market_futoi",
        description=(
            "Futures Open Interest aggregated per market (moexalgo "
            "``Market.futoi()``). FO market only; for per-contract data use "
            "``moex_get_ticker_futoi``. ALGOPACK scope required.\n\n"
            "**Date format:** ``date`` must be ``\"YYYY-MM-DD\"`` (e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_market_futoi(
        market: str = "FO",
        board: str | None = None,
        date: str | None = None,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {"native": True}
            d = _date_arg(date)
            if d is not None:
                kwargs["date"] = d
            df = await session.run(lambda: m.futoi(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "date": d,
                    "futoi": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_futoi")

    @mcp.tool(
        name="moex_get_market_hi2",
        description=(
            "HI2 market-concentration index aggregated per market (moexalgo "
            "``Market.hi2()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``date`` must be ``\"YYYY-MM-DD\"`` (e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_market_hi2(
        market: str = "EQ",
        board: str | None = None,
        date: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            d = _date_arg(date)
            if d is not None:
                kwargs["date"] = d
            df = await session.run(lambda: m.hi2(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "date": d,
                    "latest": latest,
                    "hi2": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_hi2")

    @mcp.tool(
        name="moex_get_market_alerts",
        description=(
            "MegaAlerts for an entire market (moexalgo ``Market.alerts()``). "
            "ALGOPACK scope required.\n\n"
            "**Date format:** ``date`` must be ``\"YYYY-MM-DD\"`` (e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_market_alerts(
        market: str = "EQ",
        board: str | None = None,
        date: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            market_name = resolve_market(market)
            session = get_session()
            m = await session.get_market(market_name, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            d = _date_arg(date)
            if d is not None:
                kwargs["date"] = d
            df = await session.run(lambda: m.alerts(**kwargs))
            return _ok(
                {
                    "market": market_name,
                    "board": board,
                    "date": d,
                    "latest": latest,
                    "alerts": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_market_alerts")


__all__ = ["register_market_tools", "Period"]
