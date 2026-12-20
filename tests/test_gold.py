import pandas as pd

from config.settings import G1_MONTH_BRANCH, G2_LATE_BRANCH, G2_LATE_MONTH, G3_CATEGORY_TYPE, G4_FINES
from src.gold import build_gold
from src.gold_checks import check_gold


def _silver():
    branches = pd.DataFrame({
        "branch_id": ["B01"],
        "branch_name": ["Abbeygate"],
    })
    items = pd.DataFrame({
        "item_id": ["I0001", "I0002"],
        "category": ["Fiction", "Film"],
        "item_type": ["Book", "DVD"],
    })
    loans = pd.DataFrame({
        "loan_id": ["L1", "L2", "L3"],
        "member_id": ["M00001", "M00001", "M00001"],
        "item_id": ["I0001", "I0001", "I0002"],
        "branch_id": ["B01", "B01", "B01"],
        "branch_name": ["Abbeygate", "Abbeygate", "Abbeygate"],
        "loan_date": [pd.Timestamp("2025-01-10"), pd.Timestamp("2025-01-15"),
                      pd.Timestamp("2025-02-01")],
        "due_date": [pd.Timestamp("2025-01-31"), pd.Timestamp("2025-01-31"),
                     pd.Timestamp("2025-02-08")],
        "return_date": [pd.Timestamp("2025-01-20"), pd.Timestamp("2025-02-05"), None],
        "fine_charged": [1.00, 0.00, float("nan")],
        "valid_return": [True, True, False],
        "is_late": [False, True, False],
        "fine_is_negative": [False, False, False],
        "fine_above_cap": [False, False, False],
    })
    return {"branches": branches, "items": items, "loans": loans}


def test_gold_reconciles_and_grain_unique(tmp_path):
    silver = _silver()
    gold = build_gold(silver, out_dir=tmp_path)
    checks = check_gold(gold, silver)
    failures = [c for c in checks if not c["passed"]]
    assert failures == []

    assert int(gold[G1_MONTH_BRANCH]["loans"].sum()) == 3
    assert int(gold[G3_CATEGORY_TYPE]["loans"].sum()) == 3
    assert int(gold[G4_FINES]["loans"].sum()) == 3
    assert round(float(gold[G4_FINES]["total_fine_gbp"].sum()), 2) == 1.00


def test_g2_counts_valid_returns_only(tmp_path):
    silver = _silver()
    gold = build_gold(silver, out_dir=tmp_path)
    # Two valid returns (L1, L2), one late (L2); the open loan L3 is excluded.
    g2b = gold[G2_LATE_BRANCH]
    g2m = gold[G2_LATE_MONTH]
    assert int(g2b["returns"].sum()) == 2
    assert int(g2b["late_returns"].sum()) == 1
    assert int(g2m["returns"].sum()) == 2
