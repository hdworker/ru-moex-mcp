# moex-mcp Usage Rules

Rules for calling the MOEX MCP server tools correctly. Learned from real errors — follow these to avoid failed tool calls.

## Core Rules

### 1. Date format: `YYYY-MM-DD` ONLY

**All date arguments** (`start`, `end`, `date`) across ALL tools must be date-only strings:

```
✅ "2026-06-04"
❌ "2026-06-04 14:00:00"     → Invalid isoformat string
❌ "2026-06-04T14:00:00"     → Invalid isoformat string
❌ "04.06.2026"              → Invalid isoformat string
❌ "June 4, 2026"            → Invalid isoformat string
```

This applies to:
- `moex_get_ticker_candles` — `start`, `end`
- `moex_get_ticker_tradestats` — `start`, `end`
- `moex_get_ticker_orderstats` — `start`, `end`
- `moex_get_ticker_obstats` — `start`, `end`
- `moex_get_ticker_futoi` — `start`, `end`
- `moex_get_ticker_hi2` — `start`, `end`
- `moex_get_ticker_alerts` — `start`, `end`
- `moex_get_market_tradestats` — `date`
- `moex_get_market_orderstats` — `date`
- `moex_get_market_obstats` — `date`
- `moex_get_market_futoi` — `date`
- `moex_get_market_hi2` — `date`
- `moex_get_market_alerts` — `date`

### 2. `fields` parameter: native JSON array, NOT a string

When a tool accepts `fields: list[str] | None`, pass a **native array**:

```json
✅ ["SECID", "SHORTNAME", "LOTSIZE"]
❌ "[\"SECID\", \"SHORTNAME\", \"LOTSIZE\"]"   → Input should be a valid list
❌ "SECID,SHORTNAME,LOTSIZE"                   → wrong type
```

This applies to:
- `moex_list_securities` — `fields`
- `moex_get_market_marketdata` — `fields`

### 3. Candle limit: 500 candles max per call

`moex_get_ticker_candles` returns **at most 500 candles**. Key behaviors:

| Scenario | Result |
|----------|--------|
| Wide date range + `latest=false` | Returns oldest 500 candles in range (may be empty or far from desired dates) |
| Wide date range + `latest=true` | Returns newest 500 candles (usually what you want) |
| Narrow range (< 500 candles) | Returns all candles in range |

**Rule of thumb:** Always use `latest=true` unless you specifically need historical data from the beginning of a range.

### 4. Market resolution

Use `moex_resolve_market` if unsure about market names, or use these canonical names directly:

| Alias | Canonical | Board |
|-------|-----------|-------|
| `EQ`, `shares`, `stocks` | `shares` | TQBR |
| `FO`, `forts`, `futures` | `forts` | RFUD |
| `FX`, `selt`, `currency` | `selt` | CETS |
| `bonds` | `bonds` | TQOB |
| `index` | `index` | SNDX |
| `options` | `options` | ROPD |

### 5. Candle periods

Valid period strings (case-sensitive):

```
1min, 5min, 10min, 15min, 20min, 30min
1h, 2h, 3h, 6h, 12h
1D, 5D, 10D
1W, 2W, 4W
1M
```

### 6. Auth requirements

| Auth level | Tools |
|------------|-------|
| **No auth** (public ISS) | `moex_list_engines`, `moex_list_markets`, `moex_resolve_market`, `moex_get_ticker_info` |
| **ALGOPACK token required** | All other tools (candles, marketdata, orderbook, trades, stats, alerts, futoi, hi2, calendar) |

If a tool returns `{"status": "error", "kind": "auth"}`, the `MOEXALGO_TOKEN` is missing or invalid.

### 7. Response format

All tools return a **JSON string**. Parse it first:

```json
// Success
{"market": "shares", "board": null, "candles": [...]}

// Error
{"status": "error", "op": "moex_get_ticker_candles", "kind": "broker", "error": "..."}
```

Error `kind` values:
- `auth` — missing/invalid ALGOPACK token
- `rate_limit` — HTTP 429, back off and retry
- `transport` — network/timeout error
- `broker` — moexalgo error (bad args, empty response, etc.)
- `internal` — unexpected error

## Common Workflows

### Get top liquid stocks

```
1. moex_get_market_marketdata(market="EQ", fields=["SECID", "VALTODAY", "VOLTODAY", "LAST", "LASTCHANGEPRCNT"])
2. Sort by VALTODAY descending
3. Pick top 3-10
```

### Get intraday candles for a stock

```
moex_get_ticker_candles(
  secid="SBER",
  start="2026-06-04",
  end="2026-06-04",
  period="1min",
  latest=true
)
```

Note: candles include after-hours trading (14:00–23:50 MSK for evening session).

### Get order book snapshot

```
moex_get_ticker_orderbook(secid="SBER")
```

### Get recent trades

```
moex_get_ticker_trades(secid="SBER")
```

## Anti-patterns (what NOT to do)

1. **Don't** pass datetime strings to date fields — moexalgo only accepts `YYYY-MM-DD`
2. **Don't** pass JSON-encoded strings to `fields` — use native arrays
3. **Don't** assume candles cover full trading hours — moexalgo returns what's available, up to 500
4. **Don't** forget `latest=true` for recent candle data
5. **Don't** use `moex_get_market_candles` for per-instrument history — it only returns 2 latest minute-candles per instrument; use `moex_get_ticker_candles` instead
6. **Don't** pass `board` unless the secid is listed on multiple boards — it's optional and usually unnecessary
