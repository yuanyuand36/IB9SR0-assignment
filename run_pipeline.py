"""End-to-end pipeline: bronze -> silver -> gold, with checks at each layer.

Usage:
    PYTHONPATH=src python run_pipeline.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src import bronze, gold, gold_checks, silver, silver_checks  # noqa: E402


def main() -> None:
    manifest = bronze.build_bronze()
    bronze_checks = bronze.check_bronze(manifest)

    tables = silver.build_silver()
    silver_checks_list = silver_checks.check_silver(tables)

    gold_tables = gold.build_gold(tables)
    gold_checks_list = gold_checks.check_gold(gold_tables, tables)

    report = {
        "bronze": bronze_checks,
        "silver": silver_checks_list,
        "gold": gold_checks_list,
    }
    out = ROOT / "data" / "processed" / "checks.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    failed = [c for c in bronze_checks if not c.get("passed", True)]
    failed += [c for c in silver_checks_list
               if c.get("action") == "fail" and c.get("bad_rows", 0) > 0]
    failed += [c for c in gold_checks_list if not c.get("passed", True)]
    print(f"Bronze rows: " + ", ".join(f"{k}: {v['rows']}" for k, v in manifest['tables'].items()))
    print(f"Silver: branches={len(tables['branches'])}, members={len(tables['members'])}, "
          f"items={len(tables['items'])}, loans={len(tables['loans'])}")
    for g, df in gold_tables.items():
        print(f"Gold {g}: {len(df)} rows")
    if failed:
        print("FAILED checks:")
        for c in failed:
            print(" -", c)
        sys.exit(1)
    print("All reconciliation checks passed.")


if __name__ == "__main__":
    main()
