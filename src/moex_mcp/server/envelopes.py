"""Shared ``_ok`` / ``_err`` envelope helpers for moex-mcp tool modules.

Mirrors bybit-mcp's :file:`server/tools_*.py` convention: every tool returns
a JSON string. Successes wrap the payload; failures produce a uniform
``{"status": "error", "op": <tool_name>, "error": ...}`` envelope so the LLM
can react uniformly.
"""

from __future__ import annotations

import json
from typing import Any

from moex_mcp.client.errors import (
    MoexAlgoAuthError,
    MoexAlgoError,
    MoexAlgoRateLimitError,
    MoexAlgoTransportError,
)


def _ok(data: Any) -> str:
    """Serialise a successful payload to a JSON string."""
    return json.dumps(data, ensure_ascii=False, default=str)


def _err(exc: Exception, op: str) -> str:
    """Serialise a typed moexalgo error to a JSON error envelope.

    Different error subclasses get slightly different envelope shapes so the
    LLM can distinguish auth (needs reconfiguration) from transport
    (transient, retry) from rate-limit (backoff) from generic (likely a bad
    argument).
    """
    if isinstance(exc, MoexAlgoAuthError):
        return json.dumps(
            {
                "status": "error",
                "op": op,
                "kind": "auth",
                "error": str(exc),
                "hint": (
                    "Set MOEXALGO_TOKEN env var to a valid ALGOPACK API key "
                    "(https://data.moex.com/personal-account)"
                ),
            },
            ensure_ascii=False,
        )
    if isinstance(exc, MoexAlgoRateLimitError):
        return json.dumps(
            {
                "status": "error",
                "op": op,
                "kind": "rate_limit",
                "error": str(exc),
                "hint": "Back off and retry; the broker enforced its quota.",
            },
            ensure_ascii=False,
        )
    if isinstance(exc, MoexAlgoTransportError):
        return json.dumps(
            {
                "status": "error",
                "op": op,
                "kind": "transport",
                "error": str(exc),
            },
            ensure_ascii=False,
        )
    if isinstance(exc, MoexAlgoError):
        return json.dumps(
            {
                "status": "error",
                "op": op,
                "kind": "broker",
                "error": str(exc),
            },
            ensure_ascii=False,
        )
    return json.dumps(
        {"status": "error", "op": op, "kind": "internal", "error": str(exc)},
        ensure_ascii=False,
    )


__all__ = ["_ok", "_err"]
