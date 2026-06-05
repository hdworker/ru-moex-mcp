"""FastMCP server package for moex-mcp.

Tool surface (read-only, no mandate gate — moex ISS has no write endpoints):

**Meta (engine / market discovery)**:
    moex_list_engines, moex_list_markets, moex_resolve_market

**Market-level (cross-instrument queries)**:
    moex_list_securities, moex_get_market_candles, moex_get_market_marketdata,
    moex_get_market_trades, moex_get_market_tradestats,
    moex_get_market_orderstats, moex_get_market_obstats,
    moex_get_market_futoi, moex_get_market_hi2, moex_get_market_alerts

**Ticker-level (single-instrument queries)**:
    moex_get_ticker_info, moex_get_ticker_candles, moex_get_ticker_orderbook,
    moex_get_ticker_trades, moex_get_ticker_tradestats,
    moex_get_ticker_orderstats, moex_get_ticker_obstats,
    moex_get_ticker_futoi, moex_get_ticker_hi2, moex_get_ticker_alerts

**Calendar (ISS datashop)**:
    moex_get_calendar

The full list of supported candle periods is in
:attr:`moex_mcp.client.models.Period`. ALGOPACK scopes (candles /
tradestats / orderstats / obstats / futoi / hi2 / alerts) require a valid
``MOEXALGO_TOKEN``; without it, those tools will return a ``MoexAlgoAuthError``
envelope.
"""
