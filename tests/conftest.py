"""Shared pytest fixtures for the moex-mcp test suite."""

from __future__ import annotations

from typing import Any

import pandas as pd
import pytest

from moex_mcp.client import session as session_mod

# ---------------------------------------------------------------------------
# Fake moexalgo session / market / ticker
# ---------------------------------------------------------------------------

class FakeTicker:
    """Stub of a moexalgo ``Ticker`` instance.

    Each method returns a deterministic pandas DataFrame or dict so the
    converter can be exercised end-to-end.
    """

    def __init__(self, secid: str, board: str | None = None) -> None:
        self.secid = secid
        self.board = board

    def info(self, native: bool = True) -> dict[str, Any]:
        return {
            "secid": self.secid,
            "board": self.board or "TQBR",
            "shortname": f"Fake {self.secid}",
            "lotsize": 10,
            "decimals": 2,
        }

    def candles(self, *, start, end, period, offset=0, latest=False, native=True):
        idx = pd.date_range(start, periods=3, freq="1h")
        return pd.DataFrame(
            {
                "open": [100.0, 101.0, 102.0],
                "high": [101.5, 102.5, 103.5],
                "low": [99.5, 100.5, 101.5],
                "close": [101.0, 102.0, 103.0],
                "volume": [1000, 2000, 3000],
                "begin": idx,
            }
        )

    def orderbook(self, native=True):
        return pd.DataFrame(
            {
                "side": ["buy", "buy", "sell", "sell"],
                "price": [99.5, 99.0, 101.0, 101.5],
                "volume": [10, 20, 30, 40],
            }
        )

    def trades(self, *, tradeno=None, recno=None, offset=0, latest=False, native=True):
        return pd.DataFrame(
            {
                "tradeno": [1, 2, 3],
                "price": [101.0, 101.5, 102.0],
                "quantity": [1, 2, 3],
                "time": pd.to_datetime(
                    ["2024-01-01 10:00:00", "2024-01-01 10:01:00", "2024-01-01 10:02:00"]
                ),
            }
        )

    def tradestats(self, *, start=None, end=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": [self.secid], "vol": [12345.0], "trades": [42]}
        )

    def orderstats(self, *, start=None, end=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": [self.secid], "spread_bid": [0.01], "spread_ask": [0.02]}
        )

    def obstats(self, *, start=None, end=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": [self.secid], "spread_avg": [0.015]}
        )

    def futoi(self, *, start=None, end=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": [self.secid], "cl": [12345], "oi": [9876]}
        )

    def hi2(self, *, start=None, end=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": [self.secid], "hi2": [0.123]}
        )

    def alerts(self, *, start=None, end=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": [self.secid], "alert_kind": ["vol_jump"], "value": [1.5]}
        )


class FakeMarket:
    """Stub of a moexalgo ``Market`` instance."""

    def __init__(self, name: str, board: str | None = None) -> None:
        self.name = name
        self.board = board
        self.calendar = self._fake_calendar_callable

    def tickers(self, *, offset=0, latest=False, native=True):
        return pd.DataFrame(
            {
                "secid": ["SBER", "GAZP", "LKOH"],
                "board": ["TQBR", "TQBR", "TQBR"],
                "shortname": ["Sberbank", "Gazprom", "Lukoil"],
            }
        )

    def candles(self, native=True):
        return pd.DataFrame(
            {
                "secid": ["SBER", "GAZP"],
                "open": [100, 200],
                "close": [101, 201],
            }
        )

    def marketdata(self, *fields, native=True):
        df = pd.DataFrame(
            {
                "secid": ["SBER", "GAZP"],
                "last": [101.0, 201.0],
                "vol_today": [1_000_000, 2_000_000],
            }
        )
        if fields:
            return df[[c for c in fields if c in df.columns]]
        return df

    def trades(self, *, tradeno=None, recno=None, offset=0, latest=False, native=True):
        return pd.DataFrame(
            {"secid": ["SBER", "GAZP"], "price": [101.0, 201.0], "quantity": [10, 20]}
        )

    def tradestats(self, *, date=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": ["SBER", "GAZP"], "vol": [1.0, 2.0]}
        )

    def orderstats(self, *, date=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": ["SBER", "GAZP"], "spread_bid": [0.01, 0.02]}
        )

    def obstats(self, *, date=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": ["SBER", "GAZP"], "spread_avg": [0.015, 0.025]}
        )

    def futoi(self, *, date=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": ["SBER"], "oi": [12345]}
        )

    def hi2(self, *, date=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": ["SBER", "GAZP"], "hi2": [0.12, 0.13]}
        )

    def alerts(self, *, date=None, latest=False, offset=0, native=True):
        return pd.DataFrame(
            {"secid": ["SBER"], "alert_kind": ["vol_jump"]}
        )

    def _fake_calendar_callable(self):
        return pd.DataFrame({"date": ["2024-01-01"], "is_trading_day": [True]})


class FakeSession:
    """Stub of :class:`MoexSession` used in tool tests."""

    def __init__(self) -> None:
        self._markets: dict[tuple[str, str | None], FakeMarket] = {}
        self._tickers: dict[tuple[str, str | None], FakeTicker] = {}

    async def get_market(self, name: str, board: str | None = None) -> FakeMarket:
        key = (name, board)
        if key not in self._markets:
            self._markets[key] = FakeMarket(name, board)
        return self._markets[key]

    async def get_ticker(self, name: str, board: str | None = None) -> FakeTicker:
        key = (name, board)
        if key not in self._tickers:
            self._tickers[key] = FakeTicker(name, board)
        return self._tickers[key]

    async def run(self, fn, *args, **kwargs):
        # The fake session invokes the lambda with no broker behind it;
        # any exception is just propagated to the tool wrapper.
        return fn(*args, **kwargs)

    @property
    def has_token(self) -> bool:
        return True


# ---------------------------------------------------------------------------
# Pytest fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _reset_session_singleton() -> None:
    """Every test starts with a clean process-wide :func:`get_session` cache."""
    session_mod.reset_session()
    yield
    session_mod.reset_session()


@pytest.fixture
def fake_session(monkeypatch: pytest.MonkeyPatch) -> FakeSession:
    """Install a :class:`FakeSession` as the cached session and return it.

    Tools modules bind :func:`get_session` at import time, so we have to
    patch the function in every place that grabbed a reference. The
    :mod:`moex_mcp.server.tools_*` modules are scanned via ``sys.modules`` to
    catch them all.
    """
    import sys

    fake = FakeSession()
    modules = ["moex_mcp.client.session", "moex_mcp.server.state"]
    for name, mod in list(sys.modules.items()):
        if name.startswith("moex_mcp.server.tools_") and mod is not None:
            modules.append(name)
    for name in modules:
        monkeypatch.setattr(name + ".get_session", lambda: fake, raising=False)
    return fake


@pytest.fixture
def no_token(monkeypatch: pytest.MonkeyPatch, tmp_path):
    """Ensure no MOEXALGO_TOKEN leaks into tests from the developer's shell.

    Also chdir to a tmp_path so the auto ``.env`` loader in
    :meth:`MoexAlgoConfig.from_env` does not pick up the project's ``.env``.
    Finally, stub ``load_dotenv`` to a no-op so dotenv cannot walk up the
    directory tree from the tmp dir to the real project root.
    """
    for key in ("MOEXALGO_TOKEN", "MOEX_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)
    # Neutralise dotenv — prevents it from finding the real .env via parent dirs.
    monkeypatch.setattr("dotenv.load_dotenv", lambda **kw: None, raising=False)
