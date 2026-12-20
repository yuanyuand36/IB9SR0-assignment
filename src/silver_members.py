"""Silver cleaning for members."""
from __future__ import annotations

import pandas as pd

from config.settings import AGE_BAND_MAP, MEMBERSHIP_TYPES
from src.dedup import resolve_key_duplicates
from src.parsing import clean_label, parse_date_series


def normalise_postcode(value):
    """Upper-case, strip, and insert the space in a 6-character no-space postcode."""
    if value is None or str(value).strip() == "" or (isinstance(value, float) and pd.isna(value)):
        return pd.NA
    s = clean_label(value).upper()
    if " " not in s and len(s) == 6:
        s = f"{s[:3]} {s[3:]}"
    return s


def clean_members(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()

    df["join_date"] = parse_date_series(df["join_date"])
    df["age_band"] = df["age_band"].map(
        lambda v: AGE_BAND_MAP.get(clean_label(v).lower(), clean_label(v))
    )
    df["membership_type"] = df["membership_type"].map(clean_label)
    df["postcode"] = df["postcode"].map(normalise_postcode)

    # Exact copies first; then resolve same member_id on the normalised
    # signature. Agreeing rows collapse to one winner; disagreeing rows are
    # flagged dedup_conflict and retained for review.
    df = df.drop_duplicates()
    sig_cols = ["join_date", "age_band", "membership_type", "home_branch_id", "postcode"]
    df, _, _ = resolve_key_duplicates(df, "member_id", sig_cols)
    return df
