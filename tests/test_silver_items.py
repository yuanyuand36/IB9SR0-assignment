import pandas as pd

from src.silver_items import clean_items, normalise_category


def _raw():
    return pd.DataFrame({
        "item_id": ["I0001", "I0002", "I0003", "I0004"],
        "title": ["A", "B", "C", "D"],
        "item_type": [" Book ", "DVD", "Audiobook", "Book"],
        "category": ["fiction", "Childrens", "Ref.", "weird category"],
        "replacement_cost": ["£18.45", "12.00", "", "25.50"],
        "home_branch_id": ["B01", "B02", "B03", "B04"],
    })


def test_category_mapped_to_canonical():
    assert normalise_category("Childrens") == "Children"
    assert normalise_category("Ref.") == "Reference"
    assert normalise_category("weird category") == "Unknown"


def test_item_type_not_title_cased():
    out = clean_items(_raw())
    assert out.loc[out["item_id"] == "I0002", "item_type"].iloc[0] == "DVD"


def test_cost_parsed_and_missing_kept():
    out = clean_items(_raw())
    cost = dict(zip(out["item_id"], out["replacement_cost"]))
    assert cost["I0001"] == 18.45
    assert pd.isna(cost["I0003"])


def test_unknown_category_kept():
    out = clean_items(_raw())
    assert out.loc[out["item_id"] == "I0004", "category"].iloc[0] == "Unknown"


def test_negative_cost_flagged():
    raw = pd.DataFrame({
        "item_id": ["I0010"],
        "title": ["X"],
        "item_type": ["Book"],
        "category": ["fiction"],
        "replacement_cost": ["-5.00"],
        "home_branch_id": ["B01"],
    })
    out = clean_items(raw)
    assert bool(out["cost_is_negative"].iloc[0])


def test_conflicting_item_rows_flagged_and_kept():
    raw = pd.DataFrame({
        "item_id": ["I0001", "I0001"],
        "title": ["A", "A"],
        "item_type": ["Book", "DVD"],
        "category": ["fiction", "film"],
        "replacement_cost": ["18.45", "12.00"],
        "home_branch_id": ["B01", "B02"],
    })
    out = clean_items(raw)
    assert len(out) == 2
    assert bool(out["dedup_conflict"].all())
