"""Reusable check primitives.

Each check returns a boolean mask (`bad`) over the input frame. Layer code
combines these masks into a check record with an action (fail / quarantine /
flag) and a count, so the test log can record what was checked and what it
showed.
"""
from __future__ import annotations

import pandas as pd


def mask_unique(df: pd.DataFrame, col: str) -> pd.Series:
    """True where the key repeats (duplicates)."""
    return df[col].duplicated(keep=False)


def mask_not_null(df: pd.DataFrame, col: str) -> pd.Series:
    """True where the value is missing."""
    return df[col].isna() | (df[col].astype(str).str.strip() == "")


def mask_accepted(df: pd.DataFrame, col: str, allowed) -> pd.Series:
    """True where the value is not in the allowed set."""
    allowed = set(allowed)
    return ~df[col].isin(allowed)


def mask_fk(df: pd.DataFrame, fk_col: str, ref_df: pd.DataFrame, ref_col: str) -> pd.Series:
    """True where the foreign key has no match in the reference table."""
    known = set(ref_df[ref_col].dropna())
    return ~df[fk_col].isin(known)


def record(name: str, bad: pd.Series, action: str, note: str = "") -> dict:
    """Package a check result for the test log."""
    return {
        "check": name,
        "action": action,
        "bad_rows": int(bad.sum()),
        "note": note,
    }
