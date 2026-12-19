"""Date and number parsing shared across the silver layer.

The generator writes dates in three formats: ISO `YYYY-MM-DD`, `dd/mm/YYYY`
and `dd Mon YYYY`. Parsing is day-first so ambiguous strings are not read as
month-first.
"""
from __future__ import annotations

import re

import pandas as pd

_DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"]


def parse_date(value):
    """Parse one date value; return pd.Timestamp or pd.NaT."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return pd.NaT
    s = str(value).strip()
    if s == "" or s.lower() in ("nan", "nat", "none"):
        return pd.NaT
    for fmt in _DATE_FORMATS:
        try:
            return pd.to_datetime(s, format=fmt)
        except (ValueError, TypeError):
            continue
    return pd.NaT


def parse_date_series(series: pd.Series) -> pd.Series:
    """Parse a whole column of dates, preserving the original index."""
    return series.map(parse_date)


def parse_money(value) -> float:
    """Strip a leading £ and thousands spaces, return float; blank -> NaN."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return float("nan")
    s = str(value).strip().replace("£", "").replace(",", "").strip()
    if s == "":
        return float("nan")
    return float(s)


# Non-GBP currency marker: other symbols, or a 3-letter code other than GBP.
_NON_GBP_RE = re.compile(r"[$€¥]|\b(?!GBP\b)[A-Z]{3}\b")


def detect_non_gbp_marker(value) -> bool:
    """True when a money string carries a non-GBP currency symbol or code."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return False
    s = str(value).strip()
    if s == "":
        return False
    return bool(_NON_GBP_RE.search(s))


_NORMALISED_WS = re.compile(r"\s+")


def clean_label(value) -> str:
    """Strip and collapse internal whitespace for a categorical label."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return _NORMALISED_WS.sub(" ", str(value).strip())
