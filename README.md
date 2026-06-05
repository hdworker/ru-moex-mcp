# moex-mcp

[![CI](https://github.com/hdworker/moex-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/hdworker/moex-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Moscow Exchange (MOEX) ISS / ALGOPACK MCP server for [Vibe-Trading](https://github.com/your-org/vibe-trading).

A thin async wrapper around the official [`moexalgo`](https://pypi.org/project/moexalgo/) Python
library, exposing 24 read-only tools to an MCP-aware agent (LLM):

* **3 meta** — engine / market / board discovery (no broker call)
* **10 market** — market-wide ALGOPACK feeds (candles, marketdata, orderbook, trades, tradestats, orderstats, obstats, futoi, hi2, alerts)
* **10 ticker** — per-instrument ALGOPACK feeds
* **1 calendar** — production calendar

There are **no write endpoints**: MOEX ISS is read-only by design, and the
ALGOPACK tier carries no trading API. As a result, moex-mcp has no mandate
gate, no kill switch, no audit ledger — every tool is callable as long as
the broker accepts the call.

## Quick start

```bash
# 1. Install
cd ~/eth/moex-mcp
uv sync --extra dev                      # or: pip install -e ".[dev]"

# 2. Configure
cp .env.example .env
$EDITOR .env                              # set MOEXALGO_TOKEN (ALGOPACK Bearer)

# 3. Run (stdio for embedding into Vibe-Trading)
uv run python -m moex_mcp.server.mcp_server --transport stdio

# 3b. Or run over HTTP for curl testing
uv run python -m moex_mcp.server.mcp_server --transport http --port 8002
```

Get an ALGOPACK API key at <https://data.moex.com/personal-account> (scope
`iss_algopack` is required for the broker endpoints; the public ISS
endpoints — engine / market / security master / ticker info — work without
any credentials).

## Tool surface

| Tool | Scope | Auth | Returns |
|------|-------|------|---------|
| `moex_list_engines` | meta | none | static: 3 engines |
| `moex_list_markets` | meta | none | static: 7 markets |
| `moex_resolve_market` | meta | none | `EQ`→`stock`, `FO`→`futures`, `FX`→`currency`, … |
| `moex_list_securities` | market | ALGOPACK | every secid in a market |
| `moex_get_market_candles` | market | ALGOPACK | 2 latest minute candles per secid |
| `moex_get_market_marketdata` | market | ALGOPACK | current snapshot (filterable) |
| `moex_get_market_trades` | market | ALGOPACK | latest public trades |
| `moex_get_market_tradestats` | market | ALGOPACK | TradeStats for the whole market |
| `moex_get_market_orderstats` | market | ALGOPACK | OrderStats for the whole market |
| `moex_get_market_obstats` | market | ALGOPACK | ObStats for the whole market |
| `moex_get_market_futoi` | market | ALGOPACK | aggregate Futoi (FO only) |
| `moex_get_market_hi2` | market | ALGOPACK | market-wide HI2 |
| `moex_get_market_alerts` | market | ALGOPACK | market-wide MegaAlerts |
| `moex_get_ticker_info` | ticker | none (public ISS) | static info for one secid |
| `moex_get_ticker_candles` | ticker | ALGOPACK | OHLCV over `[start, end]` |
| `moex_get_ticker_orderbook` | ticker | ALGOPACK | current L2 snapshot |
| `moex_get_ticker_trades` | ticker | ALGOPACK | recent public trades |
| `moex_get_ticker_tradestats` | ticker | ALGOPACK | TradeStats for one secid |
| `moex_get_ticker_orderstats` | ticker | ALGOPACK | OrderStats for one secid |
| `moex_get_ticker_obstats` | ticker | ALGOPACK | ObStats for one secid |
| `moex_get_ticker_futoi` | ticker | ALGOPACK | Futoi for one contract (FO only) |
| `moex_get_ticker_hi2` | ticker | ALGOPACK | HI2 for one secid |
| `moex_get_ticker_alerts` | ticker | ALGOPACK | MegaAlerts for one secid |
| `moex_get_calendar` | calendar | ALGOPACK | production calendar |

### Market aliases (any of these works)

| Canonical | Aliases |
|-----------|---------|
| `stock` | `stocks`, `equity`, `eq`, `shares` |
| `futures` | `forts`, `fo`, `options` |
| `currency` | `currencies`, `fx`, `selt`, `cets` |
| `bonds` | (TQOB board) |

### Candle periods

`1min`, `5min`, `10min`, `15min`, `20min`, `30min`, `1h`, `2h`, `3h`, `6h`,
`12h`, `1D`, `5D`, `10D`, `1W`, `2W`, `4W`, `1M` — exactly the strings
moexalgo's `CandlePeriod` enum accepts.

## Common Pitfalls

These are the most frequent errors when calling moex-mcp tools. The server
now includes detailed descriptions and examples in each tool's docstring,
but it's worth knowing the rules:

### Date format: `YYYY-MM-DD` only

All `start`, `end`, and `date` arguments accept **date-only strings**:

```
✅ "2026-06-04"
❌ "2026-06-04 14:00:00"   → Invalid isoformat string
❌ "2026-06-04T14:00:00"   → Invalid isoformat string
```

### `fields` parameter: native array, not a string

```json
✅ ["SECID", "LAST", "VOLTODAY"]
❌ "[\"SECID\", \"LAST\"]"   → Input should be a valid list
```

### Candle limit: 500 max

`moex_get_ticker_candles` returns at most 500 candles. Use `latest=true`
to get the most recent data; without it you may get empty results or
candles from the beginning of a wide range.

## Opencode Skill

This repository includes an opencode skill at `skills/moex-mcp-usage/` that
encodes all calling rules, anti-patterns, and common workflows. Load it when
working with moex-mcp tools to avoid the errors above.

## Response envelopes

Every tool returns a JSON string. Successes serialise the data with
`json.dumps(..., default=str)`. Failures produce a uniform error envelope so
the LLM can branch on `kind`:

```jsonc
// success
{"market": "stock", "board": null, "securities": [{"secid": "SBER", ...}]}

// auth failure (401/403 from the broker)
{"status": "error", "op": "moex_get_ticker_candles", "kind": "auth",
 "error": "moex ISS auth failure (HTTP 401): ...", "hint": "Set MOEXALGO_TOKEN..."}

// rate-limited (429)
{"status": "error", "op": "...", "kind": "rate_limit",
 "error": "...", "hint": "Back off and retry; the broker enforced its quota."}

// network / timeout / DNS
{"status": "error", "op": "...", "kind": "transport", "error": "..."}

// moexalgo / bad arg
{"status": "error", "op": "...", "kind": "broker", "error": "..."}

// anything else (ValueError, etc.)
{"status": "error", "op": "...", "kind": "internal", "error": "..."}
```

The `kind` values are stable and are the only thing the LLM should branch on.

## Environment

| Var | Default | Purpose |
|-----|---------|---------|
| `MOEXALGO_TOKEN` | (empty = public ISS only) | ALGOPACK Bearer token |
| `MOEX_TOKEN` | (empty) | alias for `MOEXALGO_TOKEN` |
| `MOEXALGO_BASE_URL` | (auto) | override ISS base URL (testnet / mock) |
| `MOEX_BASE_URL` | (empty) | alias for `MOEXALGO_BASE_URL` |
| `MOEX_HTTP_TIMEOUT` | `300` | per-request timeout (seconds) |
| `MOEX_USER_AGENT` | `moex-mcp/0.1.0` | HTTP `User-Agent` header |
| `MOEX_MCP_LOG_LEVEL` | `INFO` | logger level |
| `MOEX_MCP_HOST` | `127.0.0.1` | HTTP host (when `--transport http`) |
| `MOEX_MCP_PORT` | `8002` | HTTP port (when `--transport http`) |

> **Never commit `.env`.** It's git-ignored by default and chmod 600'd
> at create time; the `.env.example` template is the only file in the
> repository that mentions the env-var names.

## Integration with Vibe-Trading

Add an entry to your Vibe-Trading `agent.json` MCP registry:

```json
{
  "mcpServers": {
    "moex": {
      "command": "uv",
      "args": ["run", "--project", "~/eth/moex-mcp", "python", "-m",
               "moex_mcp.server.mcp_server", "--transport", "stdio"],
      "env": {
        "MOEXALGO_TOKEN": "${MOEXALGO_TOKEN}"
      }
    }
  }
}
```

Or, if moex-mcp is installed in the same venv as the agent:

```json
{
  "mcpServers": {
    "moex": {
      "command": "moex-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "MOEXALGO_TOKEN": "${MOEXALGO_TOKEN}"
      }
    }
  }
}
```

## Architecture

```
+--------------------+        +---------------------------+
|   Vibe-Trading     | stdio  |   moex-mcp process        |
|   agent loop       |<------>|   - FastMCP server        |
|                    |  HTTP  |   - 24 read tools (3+10+  |
|                    |        |     10+1, no write side)  |
+--------------------+        +-------------+-------------+
                                            |
                                            v
                                +-----------------------+
                                |  moexalgo.Session     |
                                |  (sync httpx, thx     |
                                |   asyncio.to_thread)  |
                                +-----------+-----------+
                                            |
                          +-----------------+-----------------+
                          v                 v                 v
                  public ISS        ALGOPACK /iss       ALGOPACK /iss
                  (no auth)         iss_algopack Bearer  iss_algopack Bearer
                  iss.moex.com      apim.moex.com        apim.moex.com
```

* The public ISS endpoint (`https://iss.moex.com/iss`) requires no credentials
  — it serves engine / market / security-master / ticker-info queries.
* The ALGOPACK endpoint (`https://apim.moex.com/iss`) requires a Bearer
  token with `iss_algopack` scope — it serves the heavy time-series data.
* moexalgo's `Session` is synchronous and the underlying async path is
  partially broken (`BaseClient` asserts `sync=True`), so we run every
  moexalgo call through `loop.run_in_executor(None, ...)`. This serialises
  the broker access; the broker doesn't need parallelism.

## Why moexalgo (and not a hand-rolled httpx client)?

`moexalgo` is the **official** MOEX-published Python client. It is:

* Battle-tested against the broker's URL / parameter conventions
* The only documented path for ALGOPACK's `iss_algopack` scope
* Maintained by MOEX itself (the API is its public surface)

A hand-rolled client would be a multi-week project of reverse-engineering
the parameter names, the cursor pagination model, and the response schemas.
moexalgo does all of that; we just need to wrap it in an async, MCP-shaped
envelope. License-wise: moexalgo is MIT.

The one rough edge is that the async client path is broken at
`moexalgo.session.BaseClient.__init__` (`assert sync`), so we use the
synchronous `Session` and dispatch through the default executor.

## Development

```bash
make install          # uv sync --extra dev
make test             # 48 tests, ~2s
make lint             # ruff check
make format           # ruff format
make run-stdio        # stdio transport (default for Vibe-Trading)
make run-http         # HTTP transport on :8002 (curl testing)
```

## License

MIT
