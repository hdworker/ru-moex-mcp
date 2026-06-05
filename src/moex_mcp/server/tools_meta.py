"""Meta tools — engine / market discovery.

These tools are entirely static (no broker call) and serve as a discovery
surface for an LLM that doesn't know the exact spelling of a moexalgo
market alias. The market aliases moexalgo accepts are documented at
https://moexalgo.github.io/docs/python.
"""

from __future__ import annotations

from fastmcp import FastMCP

from moex_mcp.client.errors import MoexAlgoError
from moex_mcp.client.models import (
    Engine,
    resolve_engine,
    resolve_market,
)
from moex_mcp.server.envelopes import _err, _ok

# Canonical (engine, market, primary board) triples. Mirrors moexalgo's
# RESOLVE_MAP boards.
_MARKET_TABLE: dict[str, dict[str, str]] = {
    "stock": {
        "shares": "shares (TQBR)",
        "bonds": "bonds (TQOB)",
        "index": "index (SNDX)",
    },
    "futures": {
        "forts": "forts (RFUD)",
        "options": "options (ROPD)",
    },
    "currency": {
        "selt": "selt (CETS)",
    },
}


def register_meta_tools(mcp: FastMCP) -> None:
    """Register engine / market discovery tools on the given FastMCP server."""

    @mcp.tool(
        name="moex_list_engines",
        description=(
            "List the three top-level MOEX engines known to moex-mcp: "
            "``stock`` (shares / bonds / index), ``futures`` (forts / "
            "options), ``currency`` (selt). Static — no broker call."
        ),
    )
    async def moex_list_engines() -> str:
        return _ok(
            {"engines": [{"name": e.value, "label": _engine_label(e)} for e in Engine]}
        )

    @mcp.tool(
        name="moex_list_markets",
        description=(
            "List every market known to moex-mcp with its primary board. "
            "Static — no broker call. Use ``moex_resolve_market`` to confirm "
            "an arbitrary user-supplied alias (e.g. ``EQ`` → ``shares``)."
        ),
    )
    async def moex_list_markets() -> str:
        rows: list[dict[str, str]] = []
        for engine_name, markets in _MARKET_TABLE.items():
            for market_name, board in markets.items():
                rows.append(
                    {
                        "engine": engine_name,
                        "market": market_name,
                        "board": board,
                    }
                )
        return _ok({"markets": rows})

    @mcp.tool(
        name="moex_resolve_market",
        description=(
            "Normalise a user-supplied market alias (``EQ`` / ``FO`` / ``FX`` / "
            "``shares`` / ``forts`` / ``selt`` …) to the canonical moexalgo "
            "name. Returns an error envelope if the alias is unknown."
        ),
    )
    async def moex_resolve_market(name: str) -> str:
        try:
            canonical = resolve_market(name)
            return _ok(
                {
                    "input": name,
                    "market": canonical,
                    "engine": resolve_engine(canonical),
                }
            )
        except (ValueError, MoexAlgoError) as exc:
            return _err(exc, "moex_resolve_market")


def _engine_label(e: Engine) -> str:
    return {
        Engine.STOCK: "stock (акции, облигации, индексы)",
        Engine.FUTURES: "futures (фьючерсы и опционы срочного рынка)",
        Engine.CURRENCY: "currency (валютный рынок)",
    }.get(e, e.value)


__all__ = ["register_meta_tools"]
