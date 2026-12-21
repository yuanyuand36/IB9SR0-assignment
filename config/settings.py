"""Pipeline settings: all paths, identifiers and reference values live here.

Logic in src/ must not hard-code file paths, student IDs or reference lists.
"""
from pathlib import Path

# --------------------------------------------------------------------- identity
STUDENT_ID = "5791377"

# --------------------------------------------------------------------- paths
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
BRONZE_DIR = ROOT_DIR / "data" / "processed" / "bronze"
SILVER_DIR = ROOT_DIR / "data" / "processed" / "silver"
GOLD_DIR = ROOT_DIR / "data" / "processed" / "gold"

# Raw files as exported for this student ID (loans holds the branch name in column branch)
RAW_FILES = ["branches", "members", "items", "loans"]

# Baseline row counts recorded from the generated dataset (pre-cleaning).
EXPECTED_RAW_ROWS = {
    "branches": 8,
    "members": 832,
    "items": 1200,
    "loans": 6060,
}

# Required source columns per table; bronze fails if any are missing on read.
REQUIRED_COLUMNS = {
    "branches": ["branch_id", "branch_name", "area", "opened_year"],
    "members": ["member_id", "join_date", "age_band", "membership_type",
                "home_branch_id", "postcode"],
    "items": ["item_id", "title", "item_type", "category",
              "replacement_cost", "home_branch_id"],
    "loans": ["loan_id", "member_id", "item_id", "branch", "loan_date",
              "due_date", "return_date", "fine_charged"],
}

# My layout: loans holds the branch NAME in column "branch" (not an id).
LOANS_BRANCH_COL = "branch"

# ------------------------------------------------------------------ reference
# Normalised canonical labels -> accepted input spellings (lower-case key).
CATEGORY_MAP = {
    "fiction": "Fiction",
    "non-fiction": "Non-fiction",
    "non fiction": "Non-fiction",
    "nonfiction": "Non-fiction",
    "nonfiction ": "Non-fiction",
    "children": "Children",
    "childrens": "Children",
    "children's": "Children",
    "reference": "Reference",
    "ref.": "Reference",
    "film": "Film",
    "films": "Film",
}

AGE_BAND_MAP = {
    "under 12": "Under 12",
    "<12": "Under 12",
    "12-17": "12-17",
    "12 - 17": "12-17",
    "12 to 17": "12-17",
    "18-34": "18-34",
    "18 - 34": "18-34",
    "18 to 34": "18-34",
    "35-59": "35-59",
    "35 - 59": "35-59",
    "35 to 59": "35-59",
    "60+": "60+",
    "60 plus": "60+",
}

MEMBERSHIP_TYPES = ["Standard", "Junior", "Concession"]
ITEM_TYPES = ["Book", "DVD", "Audiobook"]

# Allowed fallback label for items with no recognised category / translation.
UNKNOWN_CATEGORY = "Unknown"

# Fine rules: negatives and amounts above the cap are excluded from totals.
FINE_CAP_GBP = 10.0

# Source records all amounts in this single currency; bare numbers (no symbol)
# are treated as GBP. A non-GBP marker in a money column is flagged by bronze.
CURRENCY = "GBP"
MONEY_COLUMNS = {"items": "replacement_cost", "loans": "fine_charged"}

# Standard loan period by item type (days), used for sanity checks only.
LOAN_PERIOD_DAYS = {"Book": 21, "DVD": 7, "Audiobook": 14}

# Gold output file names
G1_MONTH_BRANCH = "loans_by_month_branch.csv"
G2_LATE_BRANCH = "returns_late_by_branch.csv"
G2_LATE_MONTH = "returns_late_by_month.csv"
G3_CATEGORY_TYPE = "loans_by_category_type.csv"
G4_FINES = "fines_by_branch_category.csv"
