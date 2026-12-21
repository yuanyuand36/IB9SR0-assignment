"""Checks applied to the silver layer."""
from __future__ import annotations

import pandas as pd

from config.settings import AGE_BAND_MAP, ITEM_TYPES, MEMBERSHIP_TYPES
from src.checks import (
    mask_accepted,
    mask_fk,
    mask_not_null,
    mask_unique,
    record,
)


def check_silver(tables: dict[str, pd.DataFrame]) -> list[dict]:
    members, items, loans = tables["members"], tables["items"], tables["loans"]
    branches = tables["branches"]
    checks: list[dict] = []

    # ---- members
    checks.append(record("member_id unique", mask_unique(members, "member_id"), "fail"))
    checks.append(record("member_id not null", mask_not_null(members, "member_id"), "fail"))
    checks.append(record("member join_date parsed", mask_not_null(members, "join_date"), "fail"))
    checks.append(record("member age_band accepted",
                         mask_accepted(members, "age_band",
                                       list(dict.fromkeys(AGE_BAND_MAP.values()))), "fail"))
    checks.append(record("member membership accepted",
                         mask_accepted(members, "membership_type", MEMBERSHIP_TYPES), "fail"))
    checks.append(record("member postcode present", mask_not_null(members, "postcode"), "flag",
                         "missing postcode retained"))
    checks.append(record("member home_branch known",
                         mask_fk(members, "home_branch_id", branches, "branch_id"), "flag"))
    checks.append(record("member key conflict after normalisation",
                         members["dedup_conflict"], "fail",
                         "same member_id with disagreeing fields; retained for review"))

    # ---- items
    checks.append(record("item_id unique", mask_unique(items, "item_id"), "fail"))
    checks.append(record("item_id not null", mask_not_null(items, "item_id"), "fail"))
    checks.append(record("item_type accepted",
                         mask_accepted(items, "item_type", ITEM_TYPES), "fail"))
    checks.append(record("item replacement_cost present",
                         mask_not_null(items, "replacement_cost"), "flag",
                         "missing cost retained"))
    checks.append(record("item replacement cost non-negative",
                         items["cost_is_negative"], "flag",
                         "negative cost retained and flagged"))
    checks.append(record("item category recognised",
                         mask_accepted(items, "category",
                                       ["Fiction", "Non-fiction", "Children", "Reference",
                                        "Film", "Unknown"]), "flag"))
    checks.append(record("item key conflict after normalisation",
                         items["dedup_conflict"], "fail",
                         "same item_id with disagreeing fields; retained for review"))

    # ---- loans
    checks.append(record("loan_id unique", mask_unique(loans, "loan_id"), "fail"))
    checks.append(record("loan_id not null", mask_not_null(loans, "loan_id"), "fail"))
    checks.append(record("loan branch resolved", mask_not_null(loans, "branch_id"), "fail"))
    checks.append(record("loan loan_date parsed", mask_not_null(loans, "loan_date"), "fail"))
    checks.append(record("loan due_date parsed", mask_not_null(loans, "due_date"), "fail"))
    checks.append(record("loan key conflict after normalisation",
                         loans["dedup_conflict"], "fail",
                         "same loan_id with disagreeing fields; retained for review"))
    checks.append(record("loan member known", ~loans["member_known"], "quarantine",
                         "orphan member retained and flagged"))
    checks.append(record("loan item known", ~loans["item_known"], "quarantine",
                         "orphan item retained and flagged"))
    checks.append(record("fine negative", loans["fine_is_negative"], "flag"))
    checks.append(record("fine above cap", loans["fine_above_cap"], "flag"))
    checks.append(record("return before loan", loans["return_before_loan"], "flag"))
    checks.append(record("due date before loan date", loans["due_before_loan"], "flag",
                         "due date earlier than loan date; retained for review"))
    checks.append(record("loan before join", loans["loan_before_join"], "flag"))
    checks.append(record("return_date missing (still out/lost)",
                         mask_not_null(loans, "return_date"), "flag"))
    checks.append(record("loan open but fined", loans["open_loan_with_fine"], "flag",
                         "open loan carrying a positive fine"))
    checks.append(record("loan on-time but fined", loans["ontime_fined"], "flag",
                         "returned on time with a positive fine"))
    checks.append(record("loan overdue without fine", loans["late_no_fine"], "flag",
                         "overdue with zero/blank fine; possible waiver, observation only"))
    return checks
