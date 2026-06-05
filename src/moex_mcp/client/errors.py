"""Typed exception hierarchy for the moex-mcp client.

Mirrors the bybit-mcp shape (``BybitError`` / ``BybitAPIError`` /
``BybitAuthError`` / ``BybitTransportError``) so the MCP tools can write a
single ``except (MoexAlgoError, MoexAlgoAuthError, MoexAlgoTransportError)``
clause and produce uniform error envelopes.
"""

from __future__ import annotations


class MoexAlgoError(Exception):
    """Base error for all moexalgo / ISS failures surfaced to MCP tools."""


class MoexAlgoAuthError(MoexAlgoError):
    """Authentication / authorization failure (403 from the broker, missing
    or expired ALGOPACK token)."""


class MoexAlgoRateLimitError(MoexAlgoError):
    """HTTP 429 or ALGOPACK quota breach (the broker returns 403 with a
    quota message — we map both to this for the tool envelope)."""


class MoexAlgoTransportError(MoexAlgoError):
    """Network / timeout / 5xx — i.e. transient infrastructure failure
    rather than a broker semantic error."""
