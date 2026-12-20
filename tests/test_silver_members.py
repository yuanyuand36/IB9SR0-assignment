import pandas as pd

from src.silver_members import clean_members, normalise_postcode


def _raw():
    return pd.DataFrame({
        "member_id": ["M00001", "M00001", "M00002", "M00003"],
        "join_date": ["2025-01-04", "2025-01-04", "05/01/2025", "06 Jan 2025"],
        "age_band": ["under 12", "under 12", "12 to 17", "60 plus"],
        "membership_type": [" Junior ", " Junior ", "Junior", "Concession"],
        "home_branch_id": ["B01", "B01", "B02", "B03"],
        "postcode": ["zz23ga", "zz23ga", "ZZ4 4GX", ""],
    })


def test_postcode_inserts_space_and_upper():
    assert normalise_postcode("zz23ga") == "ZZ2 3GA"
    assert normalise_postcode("ZZ4 4GX") == "ZZ4 4GX"
    assert pd.isna(normalise_postcode(""))


def test_dedup_keeps_one_per_member():
    out = clean_members(_raw())
    assert len(out) == 3
    assert out["member_id"].tolist() == ["M00001", "M00002", "M00003"]


def test_age_band_and_membership_normalised():
    out = clean_members(_raw())
    bands = dict(zip(out["member_id"], out["age_band"]))
    assert bands["M00001"] == "Under 12"
    assert bands["M00002"] == "12-17"
    assert bands["M00003"] == "60+"
    mem = dict(zip(out["member_id"], out["membership_type"]))
    assert mem["M00001"] == "Junior"


def test_join_date_parsed():
    out = clean_members(_raw())
    assert pd.api.types.is_datetime64_any_dtype(out["join_date"])
    assert out["join_date"].notna().all()


def test_format_only_duplicate_collapses():
    raw = pd.DataFrame({
        "member_id": ["M00001", "M00001"],
        "join_date": ["2025-01-04", "04/01/2025"],
        "age_band": ["under 12", "under 12"],
        "membership_type": ["Junior", "Junior"],
        "home_branch_id": ["B01", "B01"],
        "postcode": ["ZZ2 3GA", "zz23ga"],
    })
    out = clean_members(raw)
    assert len(out) == 1
    assert not bool(out["dedup_conflict"].iloc[0])


def test_conflicting_rows_flagged_and_kept():
    raw = pd.DataFrame({
        "member_id": ["M00001", "M00001", "M00002"],
        "join_date": ["2025-01-04", "2025-02-04", "05/01/2025"],
        "age_band": ["under 12", "18 to 34", "12 to 17"],
        "membership_type": ["Junior", "Standard", "Junior"],
        "home_branch_id": ["B01", "B02", "B02"],
        "postcode": ["zz23ga", "ZZ9 9ZZ", "ZZ4 4GX"],
    })
    out = clean_members(raw)
    assert len(out) == 3  # conflict rows retained, not silently merged
    by = dict(zip(out["member_id"], out["dedup_conflict"]))
    assert bool(by["M00001"]) is True
    assert bool(by["M00002"]) is False
