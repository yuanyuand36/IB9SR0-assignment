import pandas as pd

from config.settings import REQUIRED_COLUMNS
from src.bronze import check_bronze
from src.checks import mask_unique, mask_not_null, mask_accepted, mask_fk
from src.gold_checks import _grain_unique


def test_mask_unique_flags_duplicate_key():
    df = pd.DataFrame({"member_id": ["M1", "M1", "M2"]})
    bad = mask_unique(df, "member_id")
    assert bad.tolist() == [True, True, False]


def test_mask_not_null_flags_missing_and_blank():
    df = pd.DataFrame({"postcode": ["ZZ1 1AA", "", None]})
    bad = mask_not_null(df, "postcode")
    assert bad.tolist() == [False, True, True]


def test_mask_accepted_flags_out_of_domain():
    df = pd.DataFrame({"membership": ["Junior", "Standard", "Gold"]})
    allowed = ["Standard", "Junior", "Concession"]
    bad = mask_accepted(df, "membership", allowed)
    assert bad.tolist() == [False, False, True]


def test_mask_fk_flags_orphan_reference():
    loans = pd.DataFrame({"card_id": ["C1", "C2", "C9"]})
    master = pd.DataFrame({"card_id": ["C1", "C2"]})
    bad = mask_fk(loans, "card_id", master, "card_id")
    assert bad.tolist() == [False, False, True]


def test_grain_unique_detects_duplicate_key():
    dup = pd.DataFrame({
        "month": ["2025-01", "2025-01"],
        "branch_id": ["B01", "B01"],
        "loans": [5, 3],
    })
    result = _grain_unique(dup, ["month", "branch_id"], "G1")
    assert result["passed"] is False


def test_bronze_flags_missing_required_column():
    manifest = {"tables": {"loans": {
        "columns": ["loan_id", "member_id"],
        "rows": 1, "expected_rows": 6060,
    }}}
    checks = check_bronze(manifest)
    schema = [c for c in checks if c["check"] == "required columns present loans"]
    assert schema[0]["passed"] is False
    assert schema[0]["bad_rows"] > 0


def test_bronze_passes_when_all_columns_present():
    manifest = {"tables": {"loans": {
        "columns": REQUIRED_COLUMNS["loans"],
        "rows": 6060, "expected_rows": 6060,
    }}}
    checks = check_bronze(manifest)
    schema = [c for c in checks if c["check"] == "required columns present loans"]
    assert schema[0]["passed"] is True
