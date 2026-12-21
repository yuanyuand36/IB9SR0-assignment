import pandas as pd

from src.silver_loans import clean_loans


def _refs():
    branches = pd.DataFrame({
        "branch_id": ["B01", "B02"],
        "branch_name": ["Abbeygate", "Brookfield"],
        "area": ["North", "North"],
        "opened_year": [1962, 1974],
    })
    members = pd.DataFrame({
        "member_id": ["M00001", "M00002"],
        "join_date": [pd.Timestamp("2025-01-01"), pd.Timestamp("2025-06-01")],
        "age_band": ["18-34", "35-59"],
        "membership_type": ["Standard", "Standard"],
        "home_branch_id": ["B01", "B02"],
        "postcode": ["ZZ1 1AA", "ZZ2 2BB"],
    })
    items = pd.DataFrame({
        "item_id": ["I0001", "I0002"],
        "title": ["A", "B"],
        "item_type": ["Book", "DVD"],
        "category": ["Fiction", "Film"],
        "replacement_cost": [10.0, 15.0],
        "home_branch_id": ["B01", "B02"],
    })
    return branches, members, items


def _raw():
    return pd.DataFrame({
        "loan_id": ["L00001", "L00001", "L00002", "L00003", "L00004", "L00005"],
        "member_id": ["M00001", "M00001", "M00002", "M99999", "M00001", "M00002"],
        "item_id": ["I0001", "I0001", "I0002", "I0002", "I9999", "I0001"],
        "branch": [" abbeygate ", " abbeygate ", "brookfield", "Brookfield", "Abbeygate", "Brookfield"],
        "loan_date": ["2025-01-10", "2025-01-10", "2025-06-10", "2025-03-01", "2025-01-10", "2025-05-01"],
        "due_date": ["2025-01-31", "2025-01-31", "2025-06-17", "2025-03-08", "2025-01-31", "2025-05-22"],
        "return_date": ["2025-02-05", "2025-02-05", "2025-06-16", "2025-03-05", "2025-01-05", "2025-05-22"],
        "fine_charged": ["1.00", "1.00", "0.00", "0.50", "0.00", "-2.00"],
    })


def test_dedup_and_branch_resolved():
    b, m, i = _refs()
    out = clean_loans(_raw(), b, m, i)
    assert len(out) == 5
    assert set(out["branch_id"]) == {"B01", "B02"}
    assert out["branch_name"].notna().all()


def test_orphans_flagged_not_dropped():
    b, m, i = _refs()
    out = clean_loans(_raw(), b, m, i)
    by = dict(zip(out["loan_id"], out["member_known"]))
    assert not bool(by["L00003"])
    byi = dict(zip(out["loan_id"], out["item_known"]))
    assert not bool(byi["L00004"])


def test_late_and_valid_return():
    b, m, i = _refs()
    out = clean_loans(_raw(), b, m, i)
    by = out.set_index("loan_id")
    assert bool(by.loc["L00001", "is_late"]) is True    # returned after due
    assert bool(by.loc["L00002", "is_late"]) is False   # on time
    assert bool(by.loc["L00004", "valid_return"]) is False  # return before loan
    assert bool(by.loc["L00004", "is_late"]) is False


def test_fine_flags():
    b, m, i = _refs()
    out = clean_loans(_raw(), b, m, i)
    by = out.set_index("loan_id")
    assert bool(by.loc["L00005", "fine_is_negative"])


def test_loan_before_join_flag():
    b, m, i = _refs()
    out = clean_loans(_raw(), b, m, i)
    by = out.set_index("loan_id")
    assert bool(by.loc["L00005", "loan_before_join"])  # May before Jun join


def _consistency_raw():
    return pd.DataFrame({
        "loan_id": ["L1", "L2", "L3"],
        "member_id": ["M00001", "M00001", "M00001"],
        "item_id": ["I0001", "I0001", "I0001"],
        "branch": ["abbeygate", "abbeygate", "abbeygate"],
        "loan_date": ["2025-01-10", "2025-01-10", "2025-01-10"],
        "due_date": ["2025-01-31", "2025-01-31", "2025-01-31"],
        "return_date": ["", "2025-01-20", "2025-02-05"],
        "fine_charged": ["1.50", "2.00", ""],
    })


def test_open_loan_with_fine_flag():
    b, m, i = _refs()
    out = clean_loans(_consistency_raw(), b, m, i)
    by = out.set_index("loan_id")
    assert bool(by.loc["L1", "open_loan_with_fine"]) is True
    assert bool(by.loc["L1", "ontime_fined"]) is False


def test_ontime_fined_flag():
    b, m, i = _refs()
    out = clean_loans(_consistency_raw(), b, m, i)
    by = out.set_index("loan_id")
    assert bool(by.loc["L2", "ontime_fined"]) is True
    assert bool(by.loc["L2", "is_late"]) is False


def test_late_without_fine_flag():
    b, m, i = _refs()
    out = clean_loans(_consistency_raw(), b, m, i)
    by = out.set_index("loan_id")
    assert bool(by.loc["L3", "is_late"]) is True
    assert bool(by.loc["L3", "late_no_fine"]) is True


def test_due_before_loan_flag():
    b, m, i = _refs()
    raw = pd.DataFrame({
        "loan_id": ["L7"],
        "member_id": ["M00001"],
        "item_id": ["I0001"],
        "branch": ["abbeygate"],
        "loan_date": ["2025-05-10"],
        "due_date": ["2025-05-01"],
        "return_date": [""],
        "fine_charged": ["0.00"],
    })
    out = clean_loans(raw, b, m, i)
    assert bool(out["due_before_loan"].iloc[0])


def test_unknown_branch_leaves_unresolved():
    b, m, i = _refs()
    raw = pd.DataFrame({
        "loan_id": ["L9"],
        "member_id": ["M00001"],
        "item_id": ["I0001"],
        "branch": ["some unknown branch"],
        "loan_date": ["2025-01-10"],
        "due_date": ["2025-01-31"],
        "return_date": ["2025-01-20"],
        "fine_charged": ["0.00"],
    })
    out = clean_loans(raw, b, m, i)
    assert out["branch_id"].isna().any()
    assert out["branch_name"].isna().all()
