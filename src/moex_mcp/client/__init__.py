"""MOEX client layer — wraps the synchronous moexalgo library as async."""

from moex_mcp.client.config import MoexAlgoConfig
from moex_mcp.client.converters import df_to_records, single
from moex_mcp.client.errors import (
    MoexAlgoAuthError,
    MoexAlgoError,
    MoexAlgoRateLimitError,
    MoexAlgoTransportError,
)
from moex_mcp.client.models import (
    Engine,
    MarketKind,
    Period,
    resolve_engine,
    resolve_market,
)
from moex_mcp.client.session import MoexSession, get_session, run_sync

__all__ = [
    "Engine",
    "MarketKind",
    "MoexAlgoAuthError",
    "MoexAlgoConfig",
    "MoexAlgoError",
    "MoexAlgoRateLimitError",
    "MoexAlgoTransportError",
    "MoexSession",
    "Period",
    "df_to_records",
    "get_session",
    "resolve_engine",
    "resolve_market",
    "run_sync",
    "single",
]
