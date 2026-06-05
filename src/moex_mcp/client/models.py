"""Enums + alias resolvers for the moex-mcp public surface.

We intentionally keep this layer *thin*: the source of truth for ALGOPACK
data shapes is moexalgo itself; here we expose only the names the MCP tool
arguments need (engines, markets, candle periods) and the converters in
:mod:`moex_mcp.client.converters` translate moexalgo's pandas / dict returns
into JSON-friendly structures for the MCP tool envelopes.

The :func:`resolve_market` helper accepts the same aliases moexalgo's
``RESOLVE_MAP`` does (see ``moexalgo/__init__.py``). The canonical return
value is the *first* alias of the ``Desc(...)`` entry — e.g. ``EQ`` →
``"shares"`` (TQBR), ``FO`` → ``"forts"`` (RFUD), ``FX`` → ``"selt"``
(CETS), ``bonds`` → ``"bonds"`` (TQOB). Using moexalgo's primary name keeps
the wire string stable and the broker call unambiguous.
"""

from __future__ import annotations

from enum import Enum
from typing import Final

# Mirrors ``moexalgo.RESOLVE_MAP`` (in ``moexalgo/__init__.py``). Keys are
# every alias an LLM is likely to throw at us; values are the *primary*
# name moexalgo's ``Market(...)`` factory will accept.
_MARKET_ALIASES: Final[dict[str, str]] = {
    # shares / TQBR
    "eq": "shares",
    "equity": "shares",
    "shares": "shares",
    "stocks": "shares",
    "stock": "shares",
    # bonds / TQOB
    "bonds": "bonds",
    "bond": "bonds",
    # index / SNDX
    "index": "index",
    "indices": "index",
    # futures / RFUD
    "fo": "forts",
    "forts": "forts",
    "futures": "forts",
    "future": "forts",
    "fm": "forts",
    # options / ROPD
    "options": "options",
    "option": "options",
    # currency / CETS
    "fx": "selt",
    "selt": "selt",
    "cets": "selt",
    "currency": "selt",
    "currencies": "selt",
}

# Group every market by its top-level engine — used only for the
# ``moex_list_engines`` / ``moex_list_markets`` static discovery tools.
_ENGINE_TO_MARKETS: Final[dict[str, tuple[str, ...]]] = {
    "stock": ("shares", "bonds", "index"),
    "futures": ("forts", "options"),
    "currency": ("selt",),
}


class Engine(str, Enum):
    """Top-level MOEX engine — matches ``moexalgo.engines`` module names."""

    STOCK = "stock"
    FUTURES = "futures"
    CURRENCY = "currency"


class MarketKind(str, Enum):
    """A specific market within an engine (the primary name moexalgo accepts).

    Values are the *first* alias of moexalgo's ``RESOLVE_MAP`` entries.
    """

    # stock engine
    SHARES = "shares"
    BONDS = "bonds"
    INDEX = "index"
    # futures engine
    FUTURES = "forts"  # moexalgo's primary name is "forts", not "futures"
    OPTIONS = "options"
    # currency engine
    SELT = "selt"


class Period(str, Enum):
    """ALGOPACK candle period.

    Mirrors ``moexalgo.utils.CandlePeriod`` values (which are strings like
    ``"1min"``, ``"1h"`` …). Using a string-Enum lets an LLM pass them
    verbatim without us hand-converting.
    """

    M1 = "1min"
    M5 = "5min"
    M10 = "10min"
    M15 = "15min"
    M20 = "20min"
    M30 = "30min"
    H1 = "1h"
    H2 = "2h"
    H3 = "3h"
    H6 = "6h"
    H12 = "12h"
    D1 = "1D"
    D5 = "5D"
    D10 = "10D"
    W1 = "1W"
    W2 = "2W"
    W4 = "4W"
    MO1 = "1M"

    @property
    def label(self) -> str:
        """Human-friendly label (e.g. ``"1h"`` → ``"1 hour"``)."""
        return _PERIOD_LABELS.get(self.value, self.value)


_PERIOD_LABELS: Final[dict[str, str]] = {
    "1min": "1 minute",
    "5min": "5 minutes",
    "10min": "10 minutes",
    "15min": "15 minutes",
    "20min": "20 minutes",
    "30min": "30 minutes",
    "1h": "1 hour",
    "2h": "2 hours",
    "3h": "3 hours",
    "6h": "6 hours",
    "12h": "12 hours",
    "1D": "1 day",
    "5D": "5 days",
    "10D": "10 days",
    "1W": "1 week",
    "2W": "2 weeks",
    "4W": "4 weeks",
    "1M": "1 month",
}


def resolve_engine(name: str) -> str:
    """Return the canonical engine name (``stock`` / ``futures`` / ``currency``).

    Raises:
        ValueError: Unknown engine alias.
    """
    if not name:
        raise ValueError("engine name must be non-empty")
    key = name.strip().lower()
    # Reverse-resolve: if the user passed a market name (e.g. ``shares``),
    # find the engine that contains it. Otherwise look up the alias table.
    if key in _ENGINE_TO_MARKETS:
        return key
    market = resolve_market(key)
    for engine, markets in _ENGINE_TO_MARKETS.items():
        if market in markets:
            return engine
    raise ValueError(
        f"unknown engine {name!r}; expected one of "
        f"{sorted(_ENGINE_TO_MARKETS)}"
    )


def resolve_market(name: str) -> str:
    """Return the canonical moexalgo market name for an MCP tool argument.

    Mirrors ``moexalgo.RESOLVE_MAP``: ``EQ`` / ``shares`` / ``equity`` →
    ``shares``; ``FO`` / ``futures`` / ``forts`` → ``forts``; ``FX`` /
    ``currency`` / ``selt`` → ``selt``; ``bonds`` → ``bonds``; ``index`` →
    ``index``; ``options`` → ``options``.
    """
    if not name:
        raise ValueError("market name must be non-empty")
    key = name.strip().lower()
    if key in _MARKET_ALIASES:
        return _MARKET_ALIASES[key]
    raise ValueError(
        f"unknown market {name!r}; expected one of "
        f"{sorted(set(_MARKET_ALIASES.values()))}"
    )


__all__ = [
    "Engine",
    "MarketKind",
    "Period",
    "resolve_engine",
    "resolve_market",
]
