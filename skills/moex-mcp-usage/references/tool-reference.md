# Tool Quick Reference

## Meta Tools (no auth)

| Tool | Args | Returns |
|------|------|---------|
| `moex_list_engines` | — | `["stock", "futures", "currency"]` |
| `moex_list_markets` | — | All markets with primary boards |
| `moex_resolve_market` | `name` | Canonical market name |

## Market Tools (ALGOPACK required)

| Tool | Key Args | Notes |
|------|----------|-------|
| `moex_list_securities` | `market`, `board?`, `fields?` | `fields` = array of strings |
| `moex_get_market_candles` | `market`, `board?` | 2 latest minute-candles per instrument |
| `moex_get_market_marketdata` | `market`, `board?`, `fields?` | `fields` = array of strings |
| `moex_get_market_trades` | `market`, `board?`, `tradeno?`, `recno?` | Latest public trades |
| `moex_get_market_tradestats` | `market`, `board?`, `date?`, `latest?`, `offset?` | `date` = "YYYY-MM-DD" |
| `moex_get_market_orderstats` | `market`, `board?`, `date?`, `latest?`, `offset?` | `date` = "YYYY-MM-DD" |
| `moex_get_market_obstats` | `market`, `board?`, `date?`, `latest?`, `offset?` | `date` = "YYYY-MM-DD" |
| `moex_get_market_futoi` | `market`, `board?`, `date?` | FO only, `date` = "YYYY-MM-DD" |
| `moex_get_market_hi2` | `market`, `board?`, `date?`, `latest?`, `offset?` | `date` = "YYYY-MM-DD" |
| `moex_get_market_alerts` | `market`, `board?`, `date?`, `latest?`, `offset?` | `date` = "YYYY-MM-DD" |

## Ticker Tools

| Tool | Auth | Key Args | Notes |
|------|------|----------|-------|
| `moex_get_ticker_info` | none | `secid`, `board?` | Static info |
| `moex_get_ticker_candles` | ALGOPACK | `secid`, `start`, `end`, `period?`, `board?`, `offset?`, `latest?` | **`start`/`end` = "YYYY-MM-DD"**, max 500 candles |
| `moex_get_ticker_orderbook` | ALGOPACK | `secid`, `board?` | L2 snapshot |
| `moex_get_ticker_trades` | ALGOPACK | `secid`, `board?`, `tradeno?`, `recno?` | Recent trades |
| `moex_get_ticker_tradestats` | ALGOPACK | `secid`, `start?`, `end?`, `board?`, `latest?`, `offset?` | `start`/`end` = "YYYY-MM-DD" |
| `moex_get_ticker_orderstats` | ALGOPACK | `secid`, `start?`, `end?`, `board?`, `latest?`, `offset?` | `start`/`end` = "YYYY-MM-DD" |
| `moex_get_ticker_obstats` | ALGOPACK | `secid`, `start?`, `end?`, `board?`, `latest?`, `offset?` | `start`/`end` = "YYYY-MM-DD" |
| `moex_get_ticker_futoi` | ALGOPACK | `secid`, `start?`, `end?`, `board?` | FO only, `start`/`end` = "YYYY-MM-DD" |
| `moex_get_ticker_hi2` | ALGOPACK | `secid`, `start?`, `end?`, `board?`, `latest?`, `offset?` | `start`/`end` = "YYYY-MM-DD" |
| `moex_get_ticker_alerts` | ALGOPACK | `secid`, `start?`, `end?`, `board?`, `latest?`, `offset?` | `start`/`end` = "YYYY-MM-DD" |

## Calendar

| Tool | Auth | Args | Notes |
|------|------|------|-------|
| `moex_get_calendar` | ALGOPACK | `market?`, `board?` | Production calendar |

## Candle Periods

```
1min, 5min, 10min, 15min, 20min, 30min
1h, 2h, 3h, 6h, 12h
1D, 5D, 10D
1W, 2W, 4W
1M
```

## Market Aliases

```
EQ / shares / stocks / equity → shares
FO / forts / futures → forts
FX / selt / currency / currencies → selt
bonds → bonds
index → index
options → options
```
