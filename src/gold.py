"""Gold layer: business-ready tables that feed the Tableau dashboard.

G1 loans_by_month_branch        - loans by month and branch (all loans)
G2 returns_late_by_branch       - late share of valid returns by branch
G2 returns_late_by_month        - late share of valid returns by month
G3 loans_by_category_type       - loans by item category and type
G4 fines_by_branch_category     - fines by branch and category
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from config.settings import G1_MONTH_BRANCH, G2_LATE_BRANCH, G2_LATE_MONTH, G3_CATEGORY_TYPE, G4_FINES, GOLD_DIR, UNKNOWN_CATEGORY


def _enrich(loans: pd.DataFrame, items: pd.DataFrame, branches: pd.DataFrame) -> pd.DataFrame:
    df = loans.merge(
        items[["item_id", "category", "item_type"]], on="item_id", how="left", suffixes=("", "_item")
    )
    # Orphan items (no match) fall back to Unknown category/type.
    df["category"] = df["category"].fillna(UNKNOWN_CATEGORY)
    df["item_type"] = df["item_type"].fillna(UNKNOWN_CATEGORY)
    df["month"] = df["loan_date"].dt.strftime("%Y-%m")
    return df


def build_gold(
    tables: dict[str, pd.DataFrame],
    out_dir: Path = GOLD_DIR,
) -> dict[str, pd.DataFrame]:
    loans = tables["loans"]
    items = tables["items"]
    branches = tables["branches"]
    df = _enrich(loans, items, branches)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- G1: loans by month x branch
    g1 = (
        df.groupby(["month", "branch_id", "branch_name"], as_index=False)
        .agg(loans=("loan_id", "count"))
        .sort_values(["month", "branch_id"])
    )
    g1.to_csv(out_dir / G1_MONTH_BRANCH, index=False)

    # ---- G2: late share among valid returns, by branch and by month
    valid = df[df["valid_return"]]

    def late_by(group_cols: list[str]) -> pd.DataFrame:
        g = (
            valid.groupby(group_cols, as_index=False)
            .agg(returns=("loan_id", "count"),
                 late_returns=("is_late", "sum"))
        )
        g["late_rate"] = (g["late_returns"] / g["returns"]).round(4)
        return g.sort_values(group_cols)

    g2b = late_by(["branch_id", "branch_name"])
    g2b.to_csv(out_dir / G2_LATE_BRANCH, index=False)

    g2m = late_by(["month"])
    g2m.to_csv(out_dir / G2_LATE_MONTH, index=False)

    # ---- G3: loans by category x type
    g3 = (
        df.groupby(["category", "item_type"], as_index=False)
        .agg(loans=("loan_id", "count"))
        .sort_values(["category", "item_type"])
    )
    g3.to_csv(out_dir / G3_CATEGORY_TYPE, index=False)

    # ---- G4: fines by branch x category
    # Negative fines and fines above the cap are excluded from the total;
    # blank fines are treated as 0. Orphan items already sit under Unknown.
    abnormal = df["fine_is_negative"] | df["fine_above_cap"]
    fine_df = df[~abnormal].copy()
    fine_df["fine_charged"] = fine_df["fine_charged"].fillna(0.0)
    g4 = (
        fine_df.groupby(["branch_id", "branch_name", "category"], as_index=False)
        .agg(loans=("loan_id", "count"),
             total_fine_gbp=("fine_charged", "sum"))
    )
    g4["total_fine_gbp"] = g4["total_fine_gbp"].round(2)
    g4 = g4.sort_values(["branch_id", "category"])
    g4.to_csv(out_dir / G4_FINES, index=False)

    return {
        G1_MONTH_BRANCH: g1,
        G2_LATE_BRANCH: g2b,
        G2_LATE_MONTH: g2m,
        G3_CATEGORY_TYPE: g3,
        G4_FINES: g4,
    }
