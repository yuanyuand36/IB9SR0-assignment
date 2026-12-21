"""Silver cleaning for loans."""
from __future__ import annotations

import pandas as pd

from config.settings import FINE_CAP_GBP, LOANS_BRANCH_COL
from src.dedup import resolve_key_duplicates
from src.parsing import clean_label, parse_date_series, parse_money


def resolve_branch(name: str, name_to_id: dict) -> str | None:
    key = clean_label(name).upper()
    return name_to_id.get(key)


def clean_loans(
    raw: pd.DataFrame,
    branches: pd.DataFrame,
    members: pd.DataFrame,
    items: pd.DataFrame,
) -> pd.DataFrame:
    df = raw.copy()

    # Exact duplicate rows first; then one row per loan_id.
    df = df.drop_duplicates()

    # Dates (day-first parsing).
    df["loan_date"] = parse_date_series(df["loan_date"])
    df["due_date"] = parse_date_series(df["due_date"])
    df["return_date"] = parse_date_series(df["return_date"])

    # My layout: loans carries the branch name; resolve to branch_id.
    name_to_id = {
        clean_label(b.branch_name).upper(): b.branch_id
        for b in branches.itertuples()
    }
    df["branch_id"] = df[LOANS_BRANCH_COL].map(lambda v: resolve_branch(v, name_to_id))
    df["branch_name"] = df["branch_id"].map(
        dict(zip(branches["branch_id"], branches["branch_name"]))
    )

    # Fines: strip £, blank -> NaN.
    df["fine_charged"] = df["fine_charged"].map(parse_money)

    # Referential integrity flags (orphans are retained and flagged, not dropped).
    known_members = set(members["member_id"])
    known_items = set(items["item_id"])
    df["member_known"] = df["member_id"].isin(known_members)
    df["item_known"] = df["item_id"].isin(known_items)

    # Validity flags.
    df["fine_is_negative"] = df["fine_charged"].notna() & (df["fine_charged"] < 0)
    df["fine_above_cap"] = df["fine_charged"].notna() & (df["fine_charged"] > FINE_CAP_GBP)
    df["return_before_loan"] = df["return_date"].notna() & (df["return_date"] < df["loan_date"])
    df["due_before_loan"] = (
        df["due_date"].notna() & df["loan_date"].notna()
        & (df["due_date"] < df["loan_date"])
    )
    df["valid_return"] = df["return_date"].notna() & ~df["return_before_loan"]
    df["is_late"] = df["valid_return"] & (df["return_date"] > df["due_date"])

    # Fine consistency observations (flags only, not failures): an open loan
    # should not carry a positive fine; an on-time return should not be fined;
    # an overdue loan without a fine may be a waiver and stays an observation.
    df["open_loan_with_fine"] = (
        df["return_date"].isna() & df["fine_charged"].notna() & (df["fine_charged"] > 0)
    )
    df["ontime_fined"] = df["valid_return"] & ~df["is_late"] & (df["fine_charged"] > 0)
    df["late_no_fine"] = df["is_late"] & df["fine_charged"].fillna(0).eq(0)

    # Loan placed before the member joined (independent timing check).
    join_lookup = dict(zip(members["member_id"], members["join_date"]))
    df["join_date"] = df["member_id"].map(join_lookup)
    df["loan_before_join"] = df["loan_date"].notna() & df["join_date"].notna() & (
        df["loan_date"] < df["join_date"]
    )

    sig_cols = ["member_id", "item_id", "branch_id", "loan_date", "due_date",
                "return_date", "fine_charged"]
    df, _, _ = resolve_key_duplicates(df, "loan_id", sig_cols)
    return df
