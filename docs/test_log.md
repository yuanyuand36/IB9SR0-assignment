# Test log — Student 5791377

## Environment and how checks are organised

The pipeline was built on macOS (Apple silicon), Python 3.9.6, pandas 2.2.3 and
pytest 8.4.2. The dataset was generated from student ID **5791377** and covers
the 2025 calendar year. 

1. **Automated pipeline checks** run every time `run_pipeline.py` builds the
   pipeline. Reusable check masks live in `src/checks.py`; the bronze, silver
   and gold layers apply them and write the machine-readable results to
   `data/processed/checks.json`.
2. **Automated tests** are the 39 pytest cases in `tests/`, each built around a
   small hand-written sample that asserts the parsing and cleaning functions
   behave as intended.
3. **Manual checks** are observations I made during development: the profiling
   notebook, post-cleaning distribution review, dashboard cross-check,
   determinism rebuilds and raw-file preservation review.

Check actions use three tiers. **Fail** is a hard rule that must hold in the
silver layer; a failed rule stops the pipeline. **Quarantine** keeps the row
and flags it, rather than deleting it. **Flag** records a known quality problem
for review; the pipeline continues and the row is retained.

## 1. Bronze — automated pipeline checks

**Raw row counts.** What I checked: that each source file arrived with the
baseline row count recorded for this student ID. How: `check_bronze` in
`src/bronze.py` compares the loaded row count against `EXPECTED_RAW_ROWS` in
`config/settings.py`, and a mismatch is a fail. What it showed: branches 8,
members 832, items 1,200 and loans 6,060, matching the baseline in all four
tables.

**Required source columns.** What I checked: that every table carries the
columns the silver layer expects before any cleaning starts. How:
`check_bronze` compares the loaded header list against `REQUIRED_COLUMNS` in
`config/settings.py`; a missing column is a fail rather than surfacing later as
a `KeyError`. What it showed: all required columns present in all four tables.

**Currency scope.** What I checked: that money columns use only GBP. How:
`detect_non_gbp_marker` in `src/parsing.py` scans `items.replacement_cost` and
`loans.fine_charged` for a non-£ symbol or a three-letter currency code; any
marker fails the bronze check. What it showed: 0 non-GBP markers. The source
is a single-currency system, so bare numbers are treated as GBP and no FX
conversion is applied. 

Bronze keeps the raw files untouched: raw and bronze CSV bytes match for all
four tables, and the manifest records source file, row count, columns, SHA-256
hash and UTC load time.

## 2. Silver — automated pipeline checks

After cleaning and deduplication the silver tables are branches 8, members
800, items 1,200 and loans 6,000.

### Members

What I checked: that `member_id` is unique and non-null, that `join_date`
parsed, that `age_band` and `membership_type` hold only accepted values, that
postcodes are present, that `home_branch_id` resolves to a known branch, and
that two rows sharing an ID do not disagree after normalisation. How:
`mask_unique`, `mask_not_null`, `mask_accepted` and `mask_fk` in
`src/checks.py` are applied in `src/silver_checks.py`; the conflict flag comes
from the two-stage resolver in `src/dedup.py`. What it showed: 0 duplicate
keys, 0 blank keys, 0 unparsed join dates, all age bands and membership types
inside their accepted domains; 32 members have a blank postcode and are kept
as a flag; every member home branch resolves; 0 same-ID conflicts after
normalisation. What I changed: blank postcodes were retained and not imputed,
because no reliable basis exists to fill them; the 832 raw rows collapsed to
800 members through the two-stage deduplication.

### Items

What I checked: that `item_id` is unique and non-null, that `item_type` holds
only Book / DVD / Audiobook, that replacement costs are present and
non-negative, that the category is recognised, and that same-ID rows do not
conflict after normalisation. How: the same reusable masks in `src/checks.py`,
with the negative-cost mask computed in `src/silver_items.py`. What it showed:
1,200 items with 0 duplicate or blank keys, 0 unrecognised types, 24 blank
costs retained as a flag, 0 negative costs, and 0 conflicts. Categories that
cannot be mapped to one of the five canonical labels fall back to `Unknown`
rather than being split into stray groups. What I changed: blank costs stay
null; a guessed cost would distort any cost-based aggregate, so none was filled.

### Loans

What I checked: that `loan_id` is unique and non-null, that the branch name
resolves to a `branch_id`, that `loan_date` and `due_date` parsed, that
same-ID rows do not conflict, that referenced members and items exist, and
that the date and fine values are internally consistent. How: the reusable
masks in `src/checks.py` plus the loan-level flags computed in
`src/silver_loans.py`, all recorded in `src/silver_checks.py`. What it showed:
0 duplicate or blank loan keys, 0 unresolved branches after strip/upper
normalisation, 0 unparsed loan or due dates, 0 conflicts. Sixty loans reference
an unknown member and 30 reference an unknown item; both are quarantine rows,
retained and flagged rather than dropped. Six fines are negative and three are
above the £10.00 cap; 12 returns predate the loan date; 134 loans predate the
member's join date; 273 return dates are blank; 0 open loans carry a fine, and
0 on-time returns carry a fine. One hundred sixty-four overdue loans have a
zero or blank fine, kept as an observation flag. What I changed: negative and
over-cap fines are excluded from fine totals; returns before the loan date and
missing return dates are excluded from the late-rate denominator; orphan rows
are kept so the loan count still reconciles to 6,000; the 164 overdue
no-fine loans are not upgraded to a failure because a missing fine may be a
waiver rather than a proven defect.

## 3. Gold — automated reconciliation checks

### Loan volume tables (G1, G3)

What I checked: that the month-by-branch table and the category-by-type table
reconcile to the silver loan count and that each has a unique grain. How:
`check_gold` in `src/gold_checks.py` sums the loan column and compares it with
the silver loan count, and `_grain_unique` checks the dimension key for
duplicates. What it showed: G1 has 96 rows on the key (month, branch_id) and
sums to 6,000; G3 has 9 rows on the key (category, item_type) and sums to
6,000. What I changed: nothing; both totals balance against silver.

### Late-return tables (G2, branch and month)

What I checked: that the branch and month late-return tables reconcile to
valid returns and late loans, that their grain is unique, and that every late
rate stays in [0, 1]. How: sums of `returns` and `late_returns` are compared
with the silver valid-return and late counts; the rate column is range-checked.
What it showed: 8 branch rows and 12 month rows; both reconcile to 5,715 valid
returns and 897 late returns. Branch late rates range from 12.72% to 18.43%;
monthly late rates range from 14.01% to 19.42%; all rates are within [0, 1].
What I changed: nothing. The overall late rate is 897 / 5,715 = **15.70%**.

### Fine table (G4)

What I checked: that the branch-by-category fine table has a unique grain,
reconciles after abnormal fines are excluded, keeps every fine total
non-negative, and matches an independent recomputation of eligible silver
fines. How: `check_gold` compares the G4 loan count with 6,000 minus the 9
abnormal fines, checks the fine column for negatives, and recomputes eligible
fines directly from the silver frame (excluding negative and above-cap rows,
blank fines counted as £0). What it showed: 48 rows on the key
(branch_id, category); 5,991 loans = 6,000 − 9 abnormal; total fine £1,451.60,
non-negative, and matching the independent eligible-fine recomputation of
£1,451.60. What I changed: nothing after reconciliation; the 9 abnormal rows
remain in silver but are excluded from the G4 total.

## 4. Automated tests — pytest

The suite runs with `pytest -q` and finishes at **39 passed**.

**Parsing (`test_parsing.py`, 8 cases).** What I checked: that the date parser
handles ISO, `dd/mm/yyyy` and `dd Mon yyyy` day-first formats, returns NaT for
blank and bad dates, preserves the series index, strips the £ sign from money,
collapses stray label spacing, and detects a non-GBP marker. How: small
fixed-value samples are passed to each function in `src/parsing.py` and the
parsed values are asserted. What it showed: all eight cases pass; unparsable
dates become NaT rather than being silently coerced. What I changed: nothing
after the parser matched these cases.

**Members (`test_silver_members.py`, 6 cases).** What I checked: postcode
normalisation, age-band and membership mapping, two-stage deduplication, the
join-date parse, and that agreeing format-only duplicates collapse while
disagreeing rows are flagged and kept. How: constructed member frames run
through `clean_members` in `src/silver_members.py` and the resolver in
`src/dedup.py`. What it showed: six cases pass; blank postcodes survive and
conflicts are surfaced rather than silently merged. What I changed: nothing.

**Items (`test_silver_items.py`, 6 cases).** What I checked: category mapping
to canonical labels, that `item_type` is not title-cased, cost parsing with
blanks kept, the `Unknown` fallback, the negative-cost flag, and that
conflicting item rows are flagged and retained. How: constructed item frames
run through `clean_items` in `src/silver_items.py`. What it showed: six cases
pass. What I changed: nothing.

**Loans (`test_silver_loans.py`, 10 cases).** What I checked: deduplication
and branch resolution, orphan flags on retained rows, valid-return and late
logic, fine flags, loan-before-join, open-loan-with-fine, on-time-fined,
overdue-without-fine, due-before-loan flags, and the unresolved-branch case.
How: constructed loan frames run through `clean_loans` in
`src/silver_loans.py` and the resulting flags are asserted. What it showed:
ten cases pass, including the failure-path samples that must leave a branch
unresolved or raise a flag. What I changed: nothing.

**Check primitives (`test_checks.py`, 7 cases).** What I checked: that
`mask_unique`, `mask_not_null`, `mask_accepted` and `mask_fk` flag the intended
rows, that the grain-unique check detects a duplicated dimension key, and that
the bronze required-column check fails on a missing column and passes when all
columns are present. How: synthetic frames exercise each primitive directly.
What it showed: seven cases pass, covering both the detecting and the clean
path. What I changed: nothing.

**Gold (`test_gold.py`, 2 cases).** What I checked: that a gold build
reconciles totals and keeps grain unique, and that the late counts use only
valid returns. How: `build_gold` writes to a pytest `tmp_path` directory rather
than the production gold folder, so a test run cannot overwrite the submitted
CSVs. What it showed: two cases pass. What I changed: the `out_dir` parameter
was added to `build_gold` after the original test wrote into the production
gold directory.

## 5. Manual checks

**Exploratory profiling.** Before any pipeline code, `notebooks/01_profiling.ipynb`
read the four raw CSVs and inventoried the problems the cleaning rules later
targeted; the specific findings and the actions taken are recorded in 6.1. The
notebook re-runs from a clean kernel, loads only `data/raw`, prints counts and
writes nothing.

**Confirmatory distribution and dashboard review.** After cleaning I checked the
silver distributions against the accepted label sets: age band Under 12 125,
12-17 96, 18-34 193, 35-59 216, 60+ 170; membership Standard 475, Junior 221,
Concession 104; item category Fiction 399, Non-fiction 336, Children 290,
Film 122, Reference 53; item type Book 895, DVD 186, Audiobook 119. No count
fell outside the accepted labels. In Tableau, each view's preview row count and
on-screen figures were checked against its source gold CSV: the five views draw
one table each, with no joins inside Tableau. The exported screenshots are in
`docs/screenshots/`.

**Determinism and raw preservation.** Two clean rebuilds from an empty
`data/processed/` folder produced identical gold CSV hashes, so the pipeline
is deterministic and safe to re-run. Raw files were never modified: raw and
bronze CSV bytes match for all four tables.

## 6. Findings trail

This section records the exploratory chain behind the checks: what profiling
or a check surfaced, the unexpected result, the processing defect it exposed,
and the action taken. The first subsection covers defects that were acted on;
the second covers issues deliberately retained with a reason.

### 6.1 Unexpected results that exposed a defect and were acted on

**Branch lookup.** The branch lookup against `branches.branch_name` left 121 of
6,060 raw loans unmatched on the exact string, across 24 mixed-case and
spacing spellings. The defect was that the lookup assumed clean labels, so
case and whitespace variants broke the foreign-key match. I changed
`resolve_branch` to strip and upper-case before matching; after normalisation
0 loans are unresolved.

**Date order.** Across the loan, due and return date columns, 610 loan-date
rows have a first part greater than 12, so slash dates cannot be month-first.
The defect was that a month-first parser would swap day and month on ambiguous
rows. The parser now tries ISO, `dd/mm/yyyy` and `dd Mon yyyy` day-first;
unparsed values become NaT and fail the parse check.

**Repeated member IDs.** After exact-copy removal, 64 rows share 8 repeated
IDs, and the pairs differ in written date or postcode text. The defect was
that an order-dependent "keep first" row could silently pick one variant and
hide a real disagreement. The two-stage signature resolver now collapses rows
that agree after normalisation and flags disagreements as `dedup_conflict`
for review; 0 conflicts were found in this data.

**Free-text categories.** The item category field carried 19 raw spellings of
five real categories. The defect was that free-text labels would split one
category across many groups. An explicit map in `config/settings.py` collapses
variants, and unrecognisable values fall back to `Unknown` (30 loans in gold).

**Fine amounts.** The fine distribution showed 6 negative fines and 3 fines
above the £10.00 cap, with a maximum of £300.00. The defect was missing amount
validation, which could let invalid amounts enter the fine total. Negatives and
over-cap fines are now excluded from totals, retained and flagged
(`fine_is_negative`, `fine_above_cap`).

**On-time fines inconsistency.** An early exploratory pass counted 2 on-time
loans with a positive fine; after day-first reparsing the silver consistency
check returns 0. The apparent inconsistency was a date-format mis-parse in the
exploratory pass, not a business rule. I kept `ontime_fined` as a silver flag;
the current count is 0, and the flag remains to catch a recurrence next month.

**Gold review gaps.** On review, the initial checks reconciled totals but did
not test grain uniqueness, independently recompute eligible fines, or fail on
unparsed loan or due dates. The defect was that missing checks could let
duplicate dimension rows or a one-sided fine summary pass. I added per-table
grain uniqueness, the independent G4 eligible-fine reconciliation, the loan
and due-date parse fail checks, and the three consistency flags.

**Defensive hardening.** On review, unique-key checks could not catch a blank
key, a missing source column would surface later as a `KeyError`, and negative
costs plus a due date earlier than the loan date were not checked. The defect
was a gap between the rules enforced and the failure modes next month's data
could bring. I added primary-key not-null fails on all three tables, bronze
required-column presence fails, a negative-cost flag, and a due-before-loan-date
flag. None fired on this dataset, but the rules are in place for next month's
data.

### 6.2 Issues found but deliberately retained, with the reason

**Missing member postcode (32).** No reliable basis exists to impute it, so the
blank is retained rather than filled with a guessed value.

**Missing item replacement cost (24).** The cost stays null; a guessed cost
would distort any cost-based aggregate.

**Loans referencing an unknown member (60).** Orphans are retained and flagged;
dropping them would break the reconciliation to 6,000 loans.

**Loans referencing an unknown item (30).** Retained and flagged; orphan items
fall back to `Unknown` in gold so totals still balance.

**Overdue loan with zero or blank fine (164).** This stays an observation flag
only: a missing fine may be a waiver, not a proven defect, so it is not
upgraded to a failure.

**Loan dated before the member joined (134).** A timing anomaly flagged for
business confirmation; removing the rows would change the loan count.

**Return before the loan date (12).** Excluded from the late-rate denominator;
the row is retained and flagged.

**Missing return date (273, still out or lost).** Excluded from the late rate;
retained as open.

**Negative or above-cap fine rows (9).** Amounts are excluded from the total;
the rows are kept, and the intended correct amount is not recoverable from the
data.

**December partial month (395 loans).** The month is incomplete, so the monthly
trend is reported as directional only, not compared head-to-head with full
months.
