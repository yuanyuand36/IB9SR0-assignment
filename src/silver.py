"""Silver layer orchestration: clean and deduplicate each bronze table."""
from __future__ import annotations

import pandas as pd

from config.settings import SILVER_DIR
from src import silver_branches, silver_items, silver_loans, silver_members


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(SILVER_DIR.parent / "bronze" / f"{name}.csv", dtype=str, keep_default_na=False)


def build_silver() -> dict[str, pd.DataFrame]:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    branches = silver_branches.clean_branches(_read("branches"))
    members = silver_members.clean_members(_read("members"))
    items = silver_items.clean_items(_read("items"))
    loans = silver_loans.clean_loans(_read("loans"), branches, members, items)

    for name, df in {
        "branches": branches,
        "members": members,
        "items": items,
        "loans": loans,
    }.items():
        df.to_csv(SILVER_DIR / f"{name}.csv", index=False)

    return {"branches": branches, "members": members, "items": items, "loans": loans}
