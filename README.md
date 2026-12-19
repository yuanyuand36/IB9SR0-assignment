# IB9SR0 Individual Assignment — Student 5791377

Reusable bronze / silver / gold pipeline for the fictional community-library
dataset (calendar year 2025; per my data dictionary, `loans` carries the branch
**name** in column `branch`, which joins to `branches.branch_name`).

> Staged build. This README is completed layer by layer as the pipeline is
> committed; the sections below describe what is present at each stage.

## Stage 1 — Dataset and project skeleton

- `data/raw/` — the generated raw files (evidence; regenerable from the ID).
- `data/raw/data_dictionary.md` — field definitions for the four source tables.
- `scripts/generate_library_data_by_id.py` — the module's own dataset generator,
  copied **unmodified** from the module Colab notebook
  (`library_data_generator.ipynb`, MJMortensonWarwick/AnalyticsEngineering2026),
  reused with attribution.
- `scripts/regenerate_raw.py` — wrapper that calls the generator with this
  student ID and writes `data/raw/`.
- `config/settings.py` — all settings (student ID, paths, reference labels,
  caps, currency, gold filenames); pipeline logic never hard-codes these.
- `requirements.txt` — dependencies: pandas ≥2.2, pytest ≥8.

## Regenerate the raw dataset

```bash
PYTHONPATH=src python scripts/regenerate_raw.py
```

Expected row counts: branches 8, members 832, items 1,200, loans 6,060.

## Layers (added in later stages)

- **Bronze** (`src/bronze.py`) — raw files untouched, with a manifest of rows,
  columns, SHA-256 and load time.
- **Silver** (`src/silver*.py`) — cleaned, deduplicated and flagged per table.
- **Gold** (`src/gold.py`) — business-ready tables feeding the Tableau dashboard.
