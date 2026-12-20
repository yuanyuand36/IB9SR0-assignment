import pandas as pd

from src.parsing import clean_label, parse_date, parse_money, parse_date_series, detect_non_gbp_marker


def test_parse_date_iso():
    assert parse_date("2025-01-05") == pd.Timestamp("2025-01-05")


def test_parse_date_day_first():
    assert parse_date("05/01/2025") == pd.Timestamp("2025-01-05")


def test_parse_date_named_month():
    assert parse_date("05 Jan 2025") == pd.Timestamp("2025-01-05")


def test_parse_date_blank_and_bad():
    assert pd.isna(parse_date(""))
    assert pd.isna(parse_date(None))
    assert pd.isna(parse_date("not a date"))


def test_parse_date_series_preserves_index():
    s = pd.Series(["2025-03-01", "02/03/2025", ""])
    out = parse_date_series(s)
    assert len(out) == 3 and pd.isna(out.iloc[2])


def test_parse_money_strips_pound():
    assert parse_money("£18.45") == 18.45
    assert parse_money("12.00") == 12.00
    assert pd.isna(parse_money(""))


def test_clean_label_collapses_space():
    assert clean_label("  Fiction  ") == "Fiction"
    assert clean_label("Non  fiction") == "Non fiction"


def test_non_gbp_marker_detected():
    assert detect_non_gbp_marker("£18.45") is False
    assert detect_non_gbp_marker("12.00") is False
    assert detect_non_gbp_marker("") is False
    assert detect_non_gbp_marker("GBP 10.00") is False
    assert detect_non_gbp_marker("$10.00") is True
    assert detect_non_gbp_marker("USD 10.00") is True
