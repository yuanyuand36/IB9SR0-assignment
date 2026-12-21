"""Silver cleaning for items."""
from __future__ import annotations

import pandas as pd

from config.settings import CATEGORY_MAP, ITEM_TYPES, UNKNOWN_CATEGORY
from src.dedup import resolve_key_duplicates
from src.parsing import clean_label, parse_money


def normalise_category(value) -> str:
    key = clean_label(value).lower()
    return CATEGORY_MAP.get(key, UNKNOWN_CATEGORY)


def clean_items(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()

    df["category"] = df["category"].map(normalise_category)
    df["item_type"] = df["item_type"].map(clean_label)  # keep DVD, do not title-case
    df["replacement_cost"] = df["replacement_cost"].map(parse_money)
    df["cost_is_negative"] = df["replacement_cost"].notna() & (
        df["replacement_cost"] < 0
    )

    df = df.drop_duplicates()
    sig_cols = ["item_type", "category", "replacement_cost", "home_branch_id"]
    df, _, _ = resolve_key_duplicates(df, "item_id", sig_cols)
    return df
