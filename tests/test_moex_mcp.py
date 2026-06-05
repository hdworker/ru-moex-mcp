"""Tests for the moex-mcp public surface (tool surface, converters, envelopes, models)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from moex_mcp import __version__
from moex_mcp.client.converters import df_to_records, single
from moex_mcp.client.errors import (
    MoexAlgoAuthError,
    MoexAlgoError,
    MoexAlgoRateLimitError,
    MoexAlgoTransportError,
)
from moex_mcp.client.models import (
    Period,
    resolve_engine,
    resolve_market,
)
from moex_mcp.client.session import MoexAlgoConfig
from moex_mcp.server.envelopes import _err, _ok
from moex_mcp.server.mcp_server import build_server
from moex_mcp.server.tools_calendar import register_calendar_tools
from moex_mcp.server.tools_market import register_market_tools
from moex_mcp.server.tools_meta import register_meta_tools
from moex_mcp.server.tools_ticker import register_ticker_tools


def _tool_text(result) -> str:
    """Extract the raw text payload from a FastMCP ``ToolResult``."""
    contents = getattr(result, "content", None) or []
    for item in contents:
        text = getattr(item, "text", None)
        if text is not None:
            return text
    raise AssertionError(f"no text content in ToolResult: {result!r}")


# ---------------------------------------------------------------------------
# Converter tests
# ---------------------------------------------------------------------------

def test_df_to_records_dataframe_to_json_friendly():
    df = pd.DataFrame(
        {
            "ts": pd.to_datetime(["2024-01-01 10:00", "2024-01-01 11:00"]),
            "price": [100.0, 101.5],
            "vol": [np.int64(1000), np.int64(2000)],
        }
    )
    rows = df_to_records(df)
    assert rows == [
        {"ts": "2024-01-01T10:00:00", "price": 100.0, "vol": 1000},
        {"ts": "2024-01-01T11:00:00", "price": 101.5, "vol": 2000},
    ]


def test_df_to_records_nan_to_none():
    df = pd.DataFrame({"a": [1.0, float("nan"), 3.0]})
    rows = df_to_records(df)
    assert rows[1]["a"] is None


def test_df_to_records_none_input():
    assert df_to_records(None) == []


def test_df_to_records_mapping_input():
    rows = df_to_records({"a": 1, "b": 2})
    assert rows == [{"a": 1, "b": 2}]


def test_df_to_records_iterable_input():
    rows = df_to_records([{"a": 1}, {"a": 2}])
    assert rows == [{"a": 1}, {"a": 2}]


def test_df_to_records_rejects_unsupported():
    with pytest.raises(TypeError):
        df_to_records("not-a-dataframe")


def test_single_dataframe_to_dict():
    df = pd.DataFrame({"a": [1, 2]})
    out = single(df)
    assert out == {"a": 1}


def test_single_mapping_input():
    assert single({"a": 1}) == {"a": 1}


def test_single_none_returns_none():
    assert single(None) is None


def test_single_list_input():
    assert single([{"a": 1}, {"a": 2}]) == {"a": 1}


def test_single_empty_list_returns_none():
    assert single([]) is None


def test_single_rejects_non_record():
    with pytest.raises(TypeError):
        single(42)


# ---------------------------------------------------------------------------
# Envelope tests
# ---------------------------------------------------------------------------

def test_envelope_ok_serialises_json():
    payload = _ok({"a": 1, "b": [1, 2]})
    decoded = json.loads(payload)
    assert decoded == {"a": 1, "b": [1, 2]}


def test_envelope_ok_handles_non_serialisable_via_default():
    class Foo:
        def __str__(self) -> str:
            return "foo"
    payload = _ok({"x": Foo()})
    assert "foo" in payload


def test_envelope_err_auth_carries_kind_and_hint():
    exc = MoexAlgoAuthError("HTTP 401")
    out = json.loads(_err(exc, "op"))
    assert out == {
        "status": "error",
        "op": "op",
        "kind": "auth",
        "error": "HTTP 401",
        "hint": (
            "Set MOEXALGO_TOKEN env var to a valid ALGOPACK API key "
            "(https://data.moex.com/personal-account)"
        ),
    }


def test_envelope_err_rate_limit():
    exc = MoexAlgoRateLimitError("HTTP 429")
    out = json.loads(_err(exc, "op"))
    assert out["kind"] == "rate_limit"
    assert "Back off" in out["hint"]


def test_envelope_err_transport():
    exc = MoexAlgoTransportError("boom")
    out = json.loads(_err(exc, "op"))
    assert out["kind"] == "transport"
    assert "hint" not in out


def test_envelope_err_broker():
    exc = MoexAlgoError("bad arg")
    out = json.loads(_err(exc, "op"))
    assert out["kind"] == "broker"


def test_envelope_err_unknown_exception_is_internal():
    out = json.loads(_err(ValueError("nope"), "op"))
    assert out == {
        "status": "error",
        "op": "op",
        "kind": "internal",
        "error": "nope",
    }


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

def test_resolve_engine_aliases():
    assert resolve_engine("EQ") == "stock"
    assert resolve_engine("fo") == "futures"
    assert resolve_engine("FX") == "currency"
    assert resolve_engine("shares") == "stock"
    assert resolve_engine("forts") == "futures"


def test_resolve_engine_unknown_raises():
    with pytest.raises(ValueError):
        resolve_engine("crypto")


def test_resolve_engine_empty_raises():
    with pytest.raises(ValueError):
        resolve_engine("")


def test_resolve_market_aliases():
    assert resolve_market("EQ") == "shares"
    assert resolve_market("equity") == "shares"
    assert resolve_market("shares") == "shares"
    assert resolve_market("fo") == "forts"
    assert resolve_market("futures") == "forts"
    assert resolve_market("forts") == "forts"
    assert resolve_market("FX") == "selt"
    assert resolve_market("selt") == "selt"
    assert resolve_market("bonds") == "bonds"
    assert resolve_market("index") == "index"
    assert resolve_market("options") == "options"


def test_resolve_market_unknown_raises():
    with pytest.raises(ValueError):
        resolve_market("bogus-market")


def test_period_enum_values_match_algo_constants():
    expected = {
        "1min", "5min", "10min", "15min", "20min", "30min",
        "1h", "2h", "3h", "6h", "12h",
        "1D", "5D", "10D",
        "1W", "2W", "4W", "1M",
    }
    actual = {p.value for p in Period}
    assert actual == expected


def test_period_label_human_readable():
    assert Period.M1.label == "1 minute"
    assert Period.H1.label == "1 hour"
    assert Period.D1.label == "1 day"


# ---------------------------------------------------------------------------
# Config tests
# ---------------------------------------------------------------------------

def test_config_from_env_with_token(monkeypatch):
    monkeypatch.setenv("MOEXALGO_TOKEN", "  tok-123  ")
    monkeypatch.setenv("MOEX_HTTP_TIMEOUT", "60")
    cfg = MoexAlgoConfig.from_env()
    assert cfg.has_token
    assert cfg.token == "tok-123"
    assert cfg.timeout == 60


def test_config_from_env_no_token(no_token):
    cfg = MoexAlgoConfig.from_env()
    assert not cfg.has_token
    assert cfg.timeout == 300  # default


def test_config_from_env_invalid_timeout(monkeypatch):
    monkeypatch.setenv("MOEX_HTTP_TIMEOUT", "not-a-number")
    cfg = MoexAlgoConfig.from_env()
    assert cfg.timeout == 300


# ---------------------------------------------------------------------------
# Tool smoke tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_moex_list_engines_returns_three_engines():
    mcp = build_server()
    out = await mcp.call_tool("moex_list_engines", {})
    payload = json.loads(_tool_text(out))
    assert "engines" in payload
    engines = {row["name"] for row in payload["engines"]}
    assert engines == {"stock", "futures", "currency"}


@pytest.mark.asyncio
async def test_moex_resolve_market_known_alias():
    mcp = build_server()
    out = await mcp.call_tool("moex_resolve_market", {"name": "EQ"})
    payload = json.loads(_tool_text(out))
    assert payload == {"input": "EQ", "market": "shares", "engine": "stock"}


@pytest.mark.asyncio
async def test_moex_resolve_market_unknown_returns_error_envelope():
    mcp = build_server()
    out = await mcp.call_tool("moex_resolve_market", {"name": "nope"})
    payload = json.loads(_tool_text(out))
    assert payload["status"] == "error"
    assert payload["kind"] == "internal"
    assert payload["op"] == "moex_resolve_market"


@pytest.mark.asyncio
async def test_moex_list_securities_returns_records(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_list_securities", {"market": "EQ"})
    payload = json.loads(_tool_text(out))
    assert payload["market"] == "shares"
    assert "securities" in payload
    secids = [r["secid"] for r in payload["securities"]]
    assert secids == ["SBER", "GAZP", "LKOH"]


@pytest.mark.asyncio
async def test_moex_get_market_candles_returns_records(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_market_candles", {"market": "EQ"})
    payload = json.loads(_tool_text(out))
    assert payload["market"] == "shares"
    rows = payload["candles"]
    assert len(rows) == 2
    assert rows[0]["secid"] == "SBER"


@pytest.mark.asyncio
async def test_moex_get_market_marketdata_with_fields(fake_session):
    mcp = build_server()
    out = await mcp.call_tool(
        "moex_get_market_marketdata",
        {"market": "EQ", "fields": ["secid", "last"]},
    )
    payload = json.loads(_tool_text(out))
    assert payload["fields"] == ["secid", "last"]
    for row in payload["rows"]:
        assert "secid" in row
        assert "last" in row


@pytest.mark.asyncio
async def test_moex_get_market_tradestats_with_date(fake_session):
    mcp = build_server()
    out = await mcp.call_tool(
        "moex_get_market_tradestats",
        {"market": "EQ", "date": "2024-01-01"},
    )
    payload = json.loads(_tool_text(out))
    assert payload["date"] == "2024-01-01"
    assert len(payload["tradestats"]) == 2


@pytest.mark.asyncio
async def test_moex_get_market_futoi(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_market_futoi", {"market": "FO"})
    payload = json.loads(_tool_text(out))
    assert payload["market"] == "forts"
    assert isinstance(payload["futoi"], list)


@pytest.mark.asyncio
async def test_moex_get_ticker_info(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_ticker_info", {"secid": "SBER"})
    payload = json.loads(_tool_text(out))
    assert payload["secid"] == "SBER"
    assert payload["info"]["shortname"] == "Fake SBER"


@pytest.mark.asyncio
async def test_moex_get_ticker_candles_valid_period(fake_session):
    mcp = build_server()
    out = await mcp.call_tool(
        "moex_get_ticker_candles",
        {"secid": "SBER", "start": "2024-01-01", "end": "2024-01-02", "period": "1h"},
    )
    payload = json.loads(_tool_text(out))
    assert payload["period"] == "1h"
    assert len(payload["candles"]) == 3


@pytest.mark.asyncio
async def test_moex_get_ticker_candles_invalid_period(fake_session):
    mcp = build_server()
    out = await mcp.call_tool(
        "moex_get_ticker_candles",
        {"secid": "SBER", "start": "2024-01-01", "end": "2024-01-02", "period": "bogus"},
    )
    payload = json.loads(_tool_text(out))
    assert payload["status"] == "error"
    assert payload["kind"] == "internal"
    assert "bogus" in payload["error"]


@pytest.mark.asyncio
async def test_moex_get_ticker_orderbook(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_ticker_orderbook", {"secid": "SBER"})
    payload = json.loads(_tool_text(out))
    assert len(payload["orderbook"]) == 4


@pytest.mark.asyncio
async def test_moex_get_ticker_trades(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_ticker_trades", {"secid": "SBER"})
    payload = json.loads(_tool_text(out))
    assert len(payload["trades"]) == 3
    assert "time" in payload["trades"][0]


@pytest.mark.asyncio
async def test_moex_get_ticker_futoi(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_ticker_futoi", {"secid": "SBER"})
    payload = json.loads(_tool_text(out))
    assert payload["futoi"][0]["secid"] == "SBER"


@pytest.mark.asyncio
async def test_moex_get_calendar(fake_session):
    mcp = build_server()
    out = await mcp.call_tool("moex_get_calendar", {"market": "EQ"})
    payload = json.loads(_tool_text(out))
    assert payload["market"] == "shares"
    assert payload["calendar"][0]["is_trading_day"] is True


# ---------------------------------------------------------------------------
# Server surface tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_all_tools_registered():
    """All 24 tools (3 meta + 10 market + 10 ticker + 1 calendar) must register."""
    mcp = build_server()
    tools = await mcp.list_tools()
    names = sorted(t.name for t in tools)
    assert names == sorted([
        "moex_get_calendar",
        "moex_get_market_alerts",
        "moex_get_market_candles",
        "moex_get_market_futoi",
        "moex_get_market_hi2",
        "moex_get_market_marketdata",
        "moex_get_market_obstats",
        "moex_get_market_orderstats",
        "moex_get_market_trades",
        "moex_get_market_tradestats",
        "moex_get_ticker_alerts",
        "moex_get_ticker_candles",
        "moex_get_ticker_futoi",
        "moex_get_ticker_hi2",
        "moex_get_ticker_info",
        "moex_get_ticker_obstats",
        "moex_get_ticker_orderbook",
        "moex_get_ticker_orderstats",
        "moex_get_ticker_trades",
        "moex_get_ticker_tradestats",
        "moex_list_engines",
        "moex_list_markets",
        "moex_list_securities",
        "moex_resolve_market",
    ])


@pytest.mark.asyncio
async def test_tool_schemas_have_descriptions():
    mcp = build_server()
    tools = await mcp.list_tools()
    for tool in tools:
        assert tool.description, f"tool {tool.name} has no description"
        assert tool.parameters is None or isinstance(tool.parameters, dict)


def test_version_is_set():
    assert __version__ == "0.1.0"


# ---------------------------------------------------------------------------
# Envelope + tool integration: error path
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_moex_list_securities_propagates_broker_auth_error(monkeypatch, fake_session):
    from moex_mcp.client.errors import MoexAlgoAuthError

    async def raise_auth(*args, **kwargs):
        raise MoexAlgoAuthError("HTTP 401")

    fake_session.get_market = raise_auth  # type: ignore[assignment]
    mcp = build_server()
    out = await mcp.call_tool("moex_list_securities", {"market": "EQ"})
    payload = json.loads(_tool_text(out))
    assert payload["status"] == "error"
    assert payload["kind"] == "auth"
    assert payload["op"] == "moex_list_securities"
    assert "hint" in payload


# ---------------------------------------------------------------------------
# Sanity: package wiring
# ---------------------------------------------------------------------------

def test_client_re_exports_expected_symbols():
    from moex_mcp import client
    expected = {
        "MoexAlgoConfig", "MoexSession",
        "MoexAlgoError", "MoexAlgoAuthError", "MoexAlgoRateLimitError",
        "MoexAlgoTransportError",
        "Engine", "MarketKind", "Period",
        "resolve_engine", "resolve_market",
        "df_to_records", "single",
    }
    for name in expected:
        assert hasattr(client, name), f"missing client re-export: {name}"


def test_all_register_fns_exist_and_usable():
    """Each ``register_*_tools`` function must accept a FastMCP instance."""
    from fastmcp import FastMCP

    mcp = FastMCP(name="t")
    register_meta_tools(mcp)
    register_market_tools(mcp)
    register_ticker_tools(mcp)
    register_calendar_tools(mcp)
    # No assertion needed — if any throws, the test fails.
