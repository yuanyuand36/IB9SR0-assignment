"""Silver cleaning for branches (reference table)."""
from __future__ import annotations

import pandas as pd

from src.parsing import clean_label


def clean_branches(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["branch_name"] = df["branch_name"].map(clean_label)
    df["area"] = df["area"].map(clean_label)
    df = df.drop_duplicates().reset_index(drop=True)
    return df
