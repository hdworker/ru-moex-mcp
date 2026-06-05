"""Pandas → JSON-friendly converters.

moexalgo returns pandas DataFrames by default (and ``Iterable[dict]`` if
you pass ``native=True``). FastMCP tool envelopes are JSON strings, so we
normalise both shapes to a uniform ``list[dict[str, Any]]`` with:

* ISO-8601 string timestamps (``pd.Timestamp`` → ``str``)
* ``NaN`` / ``NaT`` → ``None`` (so ``json.dumps`` produces ``null``)
* numpy scalars → native Python types

The converters are deliberately tiny and side-effect-free so they're easy to
unit-test in isolation — moexalgo's own converters are tested upstream and
we don't need to re-prove them.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd


def _normalise_value(v: Any) -> Any:
    """Coerce a single cell value to a JSON-serialisable Python primitive."""
    if v is None:
        return None
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, (np.floating,)):
        f = float(v)
        return None if (math.isnan(f) or math.isinf(f)) else f
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (pd.Timestamp,)):
        # ``isoformat()`` returns ISO-8601 with timezone if tz-aware
        return v.isoformat()
    if isinstance(v, (np.datetime64,)):
        return pd.Timestamp(v).isoformat()
    return v


def _normalise_row(row: Mapping[str, Any]) -> dict[str, Any]:
    return {k: _normalise_value(v) for k, v in row.items()}


def df_to_records(df: Any) -> list[dict[str, Any]]:
    """Normalise a moexalgo return value to a JSON-serialisable list of dicts.

    Accepts:

    * ``pandas.DataFrame`` (moexalgo default return)
    * ``Iterable[dict]`` (moexalgo ``native=True``)
    * ``dict`` (single-record moexalgo methods like ``Ticker.info()``)
    * ``None`` → empty list

    Datetimes / NaN / numpy scalars are coerced via :func:`_normalise_value`.
    """
    if df is None:
        return []
    if isinstance(df, pd.DataFrame):
        if df.empty:
            return []
        # ``to_dict(orient="records")`` yields plain Python dicts
        return [_normalise_row(rec) for rec in df.to_dict(orient="records")]
    if isinstance(df, Mapping):
        return [_normalise_row(df)]
    if isinstance(df, Iterable) and not isinstance(df, (str, bytes)):
        return [_normalise_row(r) for r in df if r is not None]
    raise TypeError(f"cannot convert {type(df).__name__} to records")


def single(df: Any) -> dict[str, Any] | None:
    """Normalise a *single* moexalgo record (e.g. ``Ticker.info()``).

    Returns ``None`` if moexalgo returned ``None`` / empty; raises
    :class:`TypeError` if the value is not a single dict-like.
    """
    if df is None:
        return None
    if isinstance(df, pd.DataFrame):
        if df.empty:
            return None
        return _normalise_row(df.iloc[0].to_dict())
    if isinstance(df, Mapping):
        return _normalise_row(df)
    if isinstance(df, list) and len(df) > 0:
        return _normalise_row(df[0])
    if isinstance(df, list):
        return None
    raise TypeError(
        f"expected a single record, got {type(df).__name__}"
    )
