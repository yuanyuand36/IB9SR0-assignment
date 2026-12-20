"""Reconciliation checks for the gold layer."""
from __future__ import annotations

import pandas as pd

from config.settings import G1_MONTH_BRANCH, G2_LATE_BRANCH, G2_LATE_MONTH, G3_CATEGORY_TYPE, G4_FINES


def _grain_unique(g: pd.DataFrame, cols: list[str], label: str) -> dict:
    """Check the grain key has no duplicated combinations in a gold table."""
    dup = g.duplicated(subset=cols, keep=False)
    return {
        "check": f"{label} grain unique",
        "passed": not bool(dup.any()),
        "note": f"{len(g)} rows, key {', '.join(cols)}",
    }


def check_gold(gold: dict[str, pd.DataFrame], silver: dict[str, pd.DataFrame]) -> list[dict]:
    loans = silver["loans"]
    g1, g2b, g2m, g3, g4 = (gold[G1_MONTH_BRANCH], gold[G2_LATE_BRANCH], gold[G2_LATE_MONTH],
                             gold[G3_CATEGORY_TYPE], gold[G4_FINES])
    checks: list[dict] = []

    total_loans = len(loans)
    valid_returns = int(loans["valid_return"].sum())
    late_returns = int(loans["is_late"].sum())
    abnormal = int((loans["fine_is_negative"] | loans["fine_above_cap"]).sum())

    # G1 and G3 reconcile to the silver loan count.
    checks.append({
        "check": "G1 loans reconcile to silver loans",
        "passed": int(g1["loans"].sum()) == total_loans,
        "note": f"G1 total {int(g1['loans'].sum())} vs silver {total_loans}",
    })
    checks.append(_grain_unique(g1, ["month", "branch_id"], "G1"))
    checks.append({
        "check": "G3 loans reconcile to silver loans",
        "passed": int(g3["loans"].sum()) == total_loans,
        "note": f"G3 total {int(g3['loans'].sum())} vs silver {total_loans}",
    })
    checks.append(_grain_unique(g3, ["category", "item_type"], "G3"))

    # G2 reconciles to valid returns and late loans; rates within [0, 1].
    for label, g in [("branch", g2b), ("month", g2m)]:
        grain_col = "branch_id" if label == "branch" else "month"
        checks.append(_grain_unique(g, [grain_col], f"G2 {label}"))
        checks.append({
            "check": f"G2 {label} returns reconcile",
            "passed": int(g["returns"].sum()) == valid_returns,
            "note": f"returns {int(g['returns'].sum())} vs valid {valid_returns}",
        })
        checks.append({
            "check": f"G2 {label} late reconcile",
            "passed": int(g["late_returns"].sum()) == late_returns,
            "note": f"late {int(g['late_returns'].sum())} vs {late_returns}",
        })
        checks.append({
            "check": f"G2 {label} late rate in [0,1]",
            "passed": bool(((g["late_rate"] >= 0) & (g["late_rate"] <= 1)).all()),
            "note": f"min {g['late_rate'].min():.4f}, max {g['late_rate'].max():.4f}",
        })

    # G4 excludes the abnormal fines; loans count, grain and fine total.
    checks.append(_grain_unique(g4, ["branch_id", "category"], "G4"))
    checks.append({
        "check": "G4 loans reconcile after excluding abnormal fines",
        "passed": int(g4["loans"].sum()) == total_loans - abnormal,
        "note": f"G4 loans {int(g4['loans'].sum())} vs {total_loans} - {abnormal} abnormal",
    })
    checks.append({
        "check": "G4 fine total non-negative",
        "passed": bool((g4["total_fine_gbp"] >= 0).all()),
        "note": f"total £{g4['total_fine_gbp'].sum():.2f}",
    })
    eligible = loans[~(loans["fine_is_negative"] | loans["fine_above_cap"])]
    expected_fines = round(float(eligible["fine_charged"].fillna(0).sum()), 2)
    g4_fines = round(float(g4["total_fine_gbp"].sum()), 2)
    checks.append({
        "check": "G4 fine total reconciles to eligible silver fines",
        "passed": abs(g4_fines - expected_fines) < 0.005,
        "note": f"G4 £{g4_fines:.2f} vs eligible £{expected_fines:.2f}",
    })
    return checks
