"""Ticker-level tools — single-instrument queries.

Mirrors the moexalgo ``Ticker(...)`` factory methods. ``secid`` is the
instrument's short code (``SBER``, ``GAZP``, ``SiH5`` …). ``board`` is
optional and only needed when the secid is listed on multiple boards.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastmcp import FastMCP

from moex_mcp.client import df_to_records, single
from moex_mcp.client.errors import MoexAlgoError
from moex_mcp.client.models import Period
from moex_mcp.client.session import get_session
from moex_mcp.server.envelopes import _err, _ok


def _date_arg(d: str | date | None) -> str | None:
    if d is None or d == "":
        return None
    if isinstance(d, date):
        return d.isoformat()
    return str(d).strip() or None


def _period_arg(p: str | None) -> str | None:
    if not p:
        return None
    p = p.strip()
    if p in {x.value for x in Period}:
        return p
    raise ValueError(
        f"unknown period {p!r}; expected one of {sorted(x.value for x in Period)}"
    )


def register_ticker_tools(mcp: FastMCP) -> None:
    """Register ticker-level read tools on the given FastMCP server."""

    @mcp.tool(
        name="moex_get_ticker_info",
        description=(
            "Static info for one instrument (moexalgo ``Ticker.info()``). "
            "Returns a single record; no broker-side date filtering. Public "
            "ISS — does not require an ALGOPACK token."
        ),
    )
    async def moex_get_ticker_info(secid: str, board: str | None = None) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            info = await session.run(lambda: t.info(native=True))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "info": single(info),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_info")

    @mcp.tool(
        name="moex_get_ticker_candles",
        description=(
            "OHLCV candles for one instrument over ``[start, end]``. "
            "``period`` is one of the ALGOPACK periods (e.g. ``1min``, ``1h``, "
            "``1D``, ``1W``, ``1M``); default ``1h``. ALGOPACK scope required.\n\n"
            "**IMPORTANT — date format:** ``start`` and ``end`` must be date-only "
            "strings in ``\"YYYY-MM-DD\"`` format (e.g. ``\"2026-06-04\"``). "
            "Do NOT include time (``\"2026-06-04 14:00:00\"`` or "
            "``\"2026-06-04T14:00:00\"`` will fail with ``Invalid isoformat``).\n\n"
            "**IMPORTANT — 500-candle limit:** moexalgo returns at most 500 candles "
            "per call. To get the most recent data, set ``latest=true``. "
            "Without ``latest``, the server returns the oldest 500 candles in range "
            "(which may be empty for narrow ranges).\n\n"
            "**Examples:**\n"
            "- ``moex_get_ticker_candles(secid=\"SBER\", start=\"2026-06-04\", end=\"2026-06-04\", period=\"1min\")`` "
            "→ up to 500 1-min candles for June 4\n"
            "- ``moex_get_ticker_candles(secid=\"GAZP\", start=\"2026-06-01\", end=\"2026-06-05\", period=\"1h\", latest=true)`` "
            "→ latest 500 hourly candles ending near June 5\n"
            "- ``moex_get_ticker_candles(secid=\"VTBR\", start=\"2026-06-01\", end=\"2026-06-05\", period=\"1D\")`` "
            "→ daily candles (well under 500)"
        ),
    )
    async def moex_get_ticker_candles(
        secid: str,
        start: str,
        end: str,
        period: str = "1h",
        board: str | None = None,
        offset: int = 0,
        latest: bool = False,
    ) -> str:
        try:
            period_str = _period_arg(period)
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            df = await session.run(
                lambda: t.candles(
                    start=start, end=end, period=period_str,
                    offset=offset, latest=latest, native=True,
                )
            )
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": start,
                    "end": end,
                    "period": period_str,
                    "candles": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_candles")

    @mcp.tool(
        name="moex_get_ticker_orderbook",
        description=(
            "Current L2 order book snapshot for one instrument (moexalgo "
            "``Ticker.orderbook()``). ALGOPACK scope required."
        ),
    )
    async def moex_get_ticker_orderbook(secid: str, board: str | None = None) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            df = await session.run(lambda: t.orderbook(native=True))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "orderbook": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_orderbook")

    @mcp.tool(
        name="moex_get_ticker_trades",
        description=(
            "Recent public trades for one instrument (moexalgo "
            "``Ticker.trades()``). For FO (futures) pass ``recno``; for EQ / "
            "FX pass ``tradeno``. ALGOPACK scope required."
        ),
    )
    async def moex_get_ticker_trades(
        secid: str,
        tradeno: int | None = None,
        recno: int | None = None,
        board: str | None = None,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {"native": True}
            if tradeno is not None:
                kwargs["tradeno"] = tradeno
            if recno is not None:
                kwargs["recno"] = recno
            df = await session.run(lambda: t.trades(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "trades": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_trades")

    @mcp.tool(
        name="moex_get_ticker_tradestats",
        description=(
            "TradeStats metrics for one instrument (moexalgo "
            "``Ticker.tradestats()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``start`` and ``end`` must be ``\"YYYY-MM-DD\"`` "
            "(e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_ticker_tradestats(
        secid: str,
        start: str | None = None,
        end: str | None = None,
        board: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            s = _date_arg(start)
            e = _date_arg(end)
            if s is not None:
                kwargs["start"] = s
            if e is not None:
                kwargs["end"] = e
            df = await session.run(lambda: t.tradestats(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": s,
                    "end": e,
                    "latest": latest,
                    "tradestats": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_tradestats")

    @mcp.tool(
        name="moex_get_ticker_orderstats",
        description=(
            "OrderStats metrics for one instrument (moexalgo "
            "``Ticker.orderstats()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``start`` and ``end`` must be ``\"YYYY-MM-DD\"`` "
            "(e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_ticker_orderstats(
        secid: str,
        start: str | None = None,
        end: str | None = None,
        board: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            s = _date_arg(start)
            e = _date_arg(end)
            if s is not None:
                kwargs["start"] = s
            if e is not None:
                kwargs["end"] = e
            df = await session.run(lambda: t.orderstats(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": s,
                    "end": e,
                    "latest": latest,
                    "orderstats": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_orderstats")

    @mcp.tool(
        name="moex_get_ticker_obstats",
        description=(
            "ObStats metrics for one instrument (moexalgo "
            "``Ticker.obstats()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``start`` and ``end`` must be ``\"YYYY-MM-DD\"`` "
            "(e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_ticker_obstats(
        secid: str,
        start: str | None = None,
        end: str | None = None,
        board: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            s = _date_arg(start)
            e = _date_arg(end)
            if s is not None:
                kwargs["start"] = s
            if e is not None:
                kwargs["end"] = e
            df = await session.run(lambda: t.obstats(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": s,
                    "end": e,
                    "latest": latest,
                    "obstats": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_obstats")

    @mcp.tool(
        name="moex_get_ticker_futoi",
        description=(
            "Futures Open Interest for one contract (moexalgo "
            "``Ticker.futoi()``). FO market only. ALGOPACK scope required.\n\n"
            "**Date format:** ``start`` and ``end`` must be ``\"YYYY-MM-DD\"`` "
            "(e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_ticker_futoi(
        secid: str,
        start: str | None = None,
        end: str | None = None,
        board: str | None = None,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {"native": True}
            s = _date_arg(start)
            e = _date_arg(end)
            if s is not None:
                kwargs["start"] = s
            if e is not None:
                kwargs["end"] = e
            df = await session.run(lambda: t.futoi(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": s,
                    "end": e,
                    "futoi": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_futoi")

    @mcp.tool(
        name="moex_get_ticker_hi2",
        description=(
            "HI2 market-concentration candles for one instrument (moexalgo "
            "``Ticker.hi2()``). ALGOPACK scope required.\n\n"
            "**Date format:** ``start`` and ``end`` must be ``\"YYYY-MM-DD\"`` "
            "(e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_ticker_hi2(
        secid: str,
        start: str | None = None,
        end: str | None = None,
        board: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            s = _date_arg(start)
            e = _date_arg(end)
            if s is not None:
                kwargs["start"] = s
            if e is not None:
                kwargs["end"] = e
            df = await session.run(lambda: t.hi2(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": s,
                    "end": e,
                    "latest": latest,
                    "hi2": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_hi2")

    @mcp.tool(
        name="moex_get_ticker_alerts",
        description=(
            "MegaAlerts for one instrument (moexalgo ``Ticker.alerts()``). "
            "ALGOPACK scope required.\n\n"
            "**Date format:** ``start`` and ``end`` must be ``\"YYYY-MM-DD\"`` "
            "(e.g. ``\"2026-06-04\"``)."
        ),
    )
    async def moex_get_ticker_alerts(
        secid: str,
        start: str | None = None,
        end: str | None = None,
        board: str | None = None,
        latest: bool = False,
        offset: int = 0,
    ) -> str:
        try:
            session = get_session()
            t = await session.get_ticker(secid, board=board)
            kwargs: dict[str, Any] = {
                "latest": latest,
                "offset": offset,
                "native": True,
            }
            s = _date_arg(start)
            e = _date_arg(end)
            if s is not None:
                kwargs["start"] = s
            if e is not None:
                kwargs["end"] = e
            df = await session.run(lambda: t.alerts(**kwargs))
            return _ok(
                {
                    "secid": secid,
                    "board": board,
                    "start": s,
                    "end": e,
                    "latest": latest,
                    "alerts": df_to_records(df),
                }
            )
        except (MoexAlgoError, ValueError) as exc:
            return _err(exc, "moex_get_ticker_alerts")


__all__ = ["register_ticker_tools"]
