# Appendix B — AI usage (prompt) log

## How I used AI (summary for the cover declaration)

- **Why:** I used the generative assistant to draft layer scaffolding, parsing
  helpers and test cases after I had already profiled the data and fixed the
  cleaning rules myself. The module expects controlled, independently checked
  and honestly declared AI use.
- **What for:** skeleton code for the bronze/silver/gold layers, reusable check
  primitives, and unit-test cases; the assistant did not choose the cleaning
  rules, reconcile the figures or design the business questions.
- **Which AI:** Doubao, a generative AI assistant. The underlying model version
  was not self-identified; no other AI coding or analytics tool was used.
- **Direct generated content:** no report prose or figure from the assistant
  was pasted into the submission unchanged. Every quoted number traces to a
  reconciled gold CSV, and every rule traces to a decision I recorded in the
  profiling notebook. The AI declaration on the cover sheet states why, what
  and which AI was used.
- **Ownership:** I confirm that the work in this submission is my own and I
  hold intellectual ownership of it; I can explain the decisions, checks and
  code on which it rests. The module's own dataset generator is reused with
  explicit attribution; all other pipeline code was written for this
  assignment.

## Working log

| # | What I asked the assistant to do | What I found in my own data, and my decision | My independent check | Disposition |
|---|---|---|---|---|
| 1 | Reproduce the dataset from student ID 5791377 and confirm my own column layout. | The brief says the ID seeds both the rows and the layout; my loans table carries the branch name in column `branch`, not a branch id. I re-ran the module generator from my ID and recorded baselines: branches 8, members 832, items 1,200, loans 6,060. | Read the raw headers and my data dictionary; row counts match the generated files. | Kept. Generator reused unmodified with attribution; I wrote the wrapper that writes `data/raw`. |
| 2 | Keep the exploratory profiling as a traceable evidence notebook. | The problems behind the cleaning decisions were found in Colab before any pipeline code. I decided to keep that profiling in the repository as `notebooks/01_profiling.ipynb`, reading the local `data/raw`, so the Section 2 decisions can be traced back to raw outputs rather than asserted later. | Re-ran the notebook from a clean kernel; it loads the four CSVs and reproduces the baseline counts and the problem counts without writing anything. | Kept. The notebook is exploratory evidence; the reusable production pipeline stays in `src/`. |
| 3 | Choose the pipeline tool, with the differences between the module's options explained. | The raw data is four flat CSVs, and aggregation groups only by single-table dimensions (month, branch, category, type), with no cross-database transactions or concurrent writes. At that scale pandas functions express the whole flow, while dbt adds environment and adapter setup that this data does not pay back. | Checked that every input is a local CSV with no database dependency, that one end-to-end run finishes in seconds, and that each figure can be recomputed from a single-table aggregation. | Kept. The choice is justified by the shape and size of this data rather than by tool ranking. |
| 4 | Build bronze to load raw untouched and record load metadata. | I wanted bronze to prove the source was preserved before any cleaning: row count, columns, SHA-256 and load time. | Compared raw and bronze CSV bytes (byte-for-byte match); manifest row counts match the recorded baseline. | Kept. |
| 5 | Draft shared parsing for the three date formats, £-money and labels. | In profiling I saw dates in ISO, `dd/mm/yyyy` and `dd Mon yyyy`; slash dates are day-first (loan-date rows have a first part > 12), so month-first parsing would swap day and month. Fines and costs carry a £; labels carry stray spaces and case differences. | Tested each date format; unparsed dates return NaT; blank money returns missing; a non-GBP symbol or three-letter code is flagged rather than assumed. | Kept. Day-first order and the blank-as-missing rule were my decisions from the profiling. |
| 6 | Clean members: normalise postcode, age band and membership; deduplicate to one row per member. | Profiling: 832 rows are 800 members — 24 exact copies and 8 `member_id`s appearing twice in different written forms; `age_band` has five bands in fifteen written forms; 32 postcodes are blank in the raw. I decided: parse the date, rebuild postcode as OUT IN, recode the band, then deduplicate on the canonical row. The near-duplicate pairs agree in value, so no row has to win over another; blank postcodes stay blank and are not imputed. | Members 832 → 800; same-ID rows agreeing after normalisation collapse; disagreeing rows are flagged `dedup_conflict` and retained for review rather than silently merged; blank postcodes retained. | Kept. I rejected an order-dependent `keep first` rule because it could hide a real conflict; conflicts are surfaced for review instead. |
| 7 | Clean items: normalise category to five labels, keep item_type as-is, parse cost, fall back to Unknown. | Profiling: 1,200 items have unique ids and no duplicates; `item_type` is clean at three values; `category` has nineteen written forms of five real categories; 24 costs are blank. I decided: parse the £ costs to numeric, leave the 24 blanks missing, collapse variants through an explicit mapping, and send unrecognisable categories to `Unknown`. | Item count stays 1,200; mapping keys match `config/settings.py`; blank costs retained, none imputed. | Kept. |
| 8 | Clean loans: resolve branch name to id; flag orphan members/items; compute validity and lateness. | Profiling: 6,060 rows are 6,000 loans plus 60 exact copies; branch names resolve after trim and case-fold; 60 rows reference an unknown member and 30 an unknown item; 12 returns predate the loan; 6 fines are negative; 3 exceed the £10 cap; 273 return dates are blank (open or never returned); 134 loans predate the member's join date in the raw. I decided: trim and fold case before the name lookup, parse the three date formats, drop the 60 exact duplicates, and flag predate returns, negatives, over-cap fines, orphans and rule-inconsistent loans for review. Open loans stay blank; a returned blank fine becomes zero only after the overdue check; orphans are kept with a flag so totals still reconcile. | Loans 6,060 → 6,000; every branch name resolves; orphan rows retained and flagged; late is defined only over valid returns (`return_date > due_date`); negatives and over-cap fines are excluded from fine totals. | Kept. Orphans are not dropped before reconciliation; an orphan item falls back to `Unknown` category in gold so the total still balances. |
| 9 | Decide the currency treatment. | The source is a single-currency library system; I decided bare numbers are GBP and I do not apply FX conversion. I wanted this stated as an explicit assumption, not an unstated default, so bronze scans the money columns and fails on any other currency marker. | Bronze scan found zero non-GBP markers across items and loans. | Kept. |
| 10 | Choose four business questions and build the gold aggregations, each reconciled to silver. | I picked questions the silver grain can answer: **Q1** loan volume by month × branch; **Q2** late-return share by branch and by month; **Q3** loan composition by category × item type; **Q4** fines by branch × category. I did not add a question the data cannot support. | Reconciled separately: Q1 month×branch loans 6,000; Q3 category×type loans 6,000; Q2 returns 5,715 / late 897 (15.70%); Q4 fines cover 5,991 loans totalling £1,451.60 after excluding the 9 abnormal fines. | Kept. Each gold table reconciled before being kept; figures map to named gold tables and columns. |
| 11 | Design the checks I wanted at each layer. | From the profiling problems I chose check masks for key uniqueness, key/required-field non-null, accepted-domain membership, and foreign-key validity, plus required-column presence on read, a negative-cost flag, a due-before-loan date flag, layer-level reconciliation to silver/gold counts and grain uniqueness on every gold table. | Every recorded check passed; bad-row counts (orphans, negatives, over-cap, date-order, missing return/postcode/cost) are recorded in the test log. | Kept. |
| 12 | Add automated unit tests and fix failures as they appear. | I wanted tests that could have caught a real problem: date parsing, postcode/band/category mapping, cost parsing, two-stage deduplication (collapse agreeing pairs, retain conflicts), branch resolution, orphan flags, late/valid-return and fine flags, and the check primitives themselves. | First run failed on NumPy bool identity (`is True`/`is False`); I rewrote the assertions to `bool(...)` comparisons. The gold test wrote to the production directory, so `build_gold` was given an optional `out_dir` and the test writes to pytest `tmp_path`. Review added failure-path cases for blank keys, missing source columns, negative costs and due-before-loan dates. Final run: **39 passed**. | Modified; final suite 39 passed, isolated from production outputs. |
| 13 | Verify safe re-run determinism. | I needed proof the pipeline gives the same result run twice, per the brief's safe re-run requirement. | Rebuilt from an empty processed folder twice; gold CSV hashes identical across rebuilds; raw files never modified. | Kept. |

## Where each decision lives in code

| Decision / rule | Repo location |
|---|---|
| Student ID, paths, reference maps, fine cap, currency, gold filenames | `config/settings.py` |
| Load raw untouched; manifest rows/columns/SHA-256; baseline and GBP checks | `src/bronze.py` (`load_raw`, `build_bronze`, `check_bronze`) |
| Three-format day-first date parse; £-money parse; label cleanup; non-GBP marker | `src/parsing.py` (`parse_date`, `parse_date_series`, `parse_money`, `clean_label`, `detect_non_gbp_marker`) |
| Reusable check masks and check record | `src/checks.py` (`mask_unique`, `mask_not_null`, `mask_accepted`, `mask_fk`, `record`) |
| Two-stage deduplication: collapse agreeing records, flag conflicts | `src/dedup.py` (`resolve_key_duplicates`) |
| Branches reference-table cleaning | `src/silver_branches.py` (`clean_branches`) |
| Members: postcode/band/membership normalisation and dedup | `src/silver_members.py` (`normalise_postcode`, `clean_members`) |
| Items: category mapping, cost parse, Unknown fallback | `src/silver_items.py` (`normalise_category`, `clean_items`) |
| Loans: branch name → id, orphan and validity/lateness flags | `src/silver_loans.py` (`resolve_branch`, `clean_loans`) |
| Silver orchestration and layer checks | `src/silver.py`, `src/silver_checks.py` |
| Gold enrichments and aggregations; gold reconciliation | `src/gold.py` (`_enrich`, `build_gold`), `src/gold_checks.py` |
| End-to-end entry point | `run_pipeline.py` |
| Automated tests | `tests/` |

Repository: `https://github.com/yuanyuand36/IB9SR0-assignment`, branch `main`.

## Suggestions I rejected or corrected

- **Order-dependent deduplication.** An early suggestion to "keep the first
  row" per key was rejected: it is sensitive to source order and could silently
  merge two conflicting records. I kept the two-stage resolver that collapses
  agreeing records and flags disagreements for review.
- **Imputing missing values.** Filling blank postcodes or costs was rejected;
  missing values are retained and flagged, so an imputed value cannot distort
  the aggregates.
- **Dropping orphan records.** Removing loans with unknown member or item was
  rejected before reconciliation; they are retained and flagged, and orphan
  items fall back to `Unknown` so gold totals balance.
- **Over-applied techniques.** Methods from other workshops were not added
  unless they applied to this library dataset; the pipeline stays focused on
  the five gold tables.

## Report wording notes

- **Children-category fines.** The zero-fine rule for Children items is a
  property observed from the module's data generator (the generator sets
  fine = 0 for Children); it is confirmed in my own data (1,049 Children
  loans, no positive fine, £0.00 total). In the report this is worded as a
  property of this generated dataset, not as a general real-world library
  policy.
- **Overdue loans without a fine** are kept as a flag-level observation (164
  in the cleaned data), not a failure: a missing fine may be a waiver, not a
  data defect.
- Checks added during review: loans `loan_date`/`due_date` parsed (fail);
  open-loan-with-fine, on-time-fined, overdue-without-fine (flags); gold grain
  uniqueness on every table; G4 fine total reconciled independently to
  eligible silver fines.

## What I could not verify at submission

- Each quoted figure traces to a named gold CSV; the on-screen dashboard
  arrangement is confirmed from the exported screenshots in `docs/screenshots/`.
- The generator script is the module's own code; any reuse is attributed in
  the README and the report.
