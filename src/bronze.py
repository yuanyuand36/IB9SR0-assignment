"""Bronze layer: load raw files untouched and record load metadata.

Bronze keeps the files exactly as exported (no cleaning, no type coercion),
and writes a manifest with source file, row count, columns, SHA-256 and load
time. The raw copy in data/raw is never modified by the pipeline.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from config.settings import (
    BRONZE_DIR,
    EXPECTED_RAW_ROWS,
    MONEY_COLUMNS,
    RAW_DIR,
    RAW_FILES,
    REQUIRED_COLUMNS,
)
from src.parsing import detect_non_gbp_marker


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_raw(name: str) -> pd.DataFrame:
    """Read a raw file as strings, preserving the original layout."""
    return pd.read_csv(RAW_DIR / f"{name}.csv", dtype=str, keep_default_na=False)


def build_bronze() -> dict:
    """Copy raw files into bronze and write the manifest. Returns the manifest."""
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {"loaded_at": datetime.now(timezone.utc).isoformat(), "tables": {}}

    for name in RAW_FILES:
        raw_path = RAW_DIR / f"{name}.csv"
        df = load_raw(name)
        bronze_path = BRONZE_DIR / f"{name}.csv"
        df.to_csv(bronze_path, index=False)

        non_gbp = 0
        if name in MONEY_COLUMNS:
            col = MONEY_COLUMNS[name]
            non_gbp = int(df[col].map(detect_non_gbp_marker).sum())

        manifest["tables"][name] = {
            "source_file": raw_path.name,
            "rows": int(len(df)),
            "columns": list(df.columns),
            "sha256": _sha256(raw_path),
            "expected_rows": EXPECTED_RAW_ROWS[name],
            "non_gbp_markers": non_gbp,
        }

    with open(BRONZE_DIR / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def check_bronze(manifest: dict) -> list[dict]:
    """Check row counts against the recorded baseline."""
    checks = []
    for name, meta in manifest["tables"].items():
        ok = meta["rows"] == meta["expected_rows"]
        checks.append({
            "check": f"raw row count {name}",
            "action": "fail",
            "bad_rows": 0 if ok else abs(meta["rows"] - meta["expected_rows"]),
            "note": f"saw {meta['rows']}, expected {meta['expected_rows']}",
            "passed": ok,
        })
        missing = [c for c in REQUIRED_COLUMNS[name] if c not in meta["columns"]]
        checks.append({
            "check": f"required columns present {name}",
            "action": "fail",
            "bad_rows": len(missing),
            "note": ("missing: " + ", ".join(missing)) if missing
                    else "all required columns present",
            "passed": not missing,
        })
        markers = meta.get("non_gbp_markers", 0)
        checks.append({
            "check": f"currency GBP only {name}",
            "action": "fail",
            "bad_rows": markers,
            "note": f"{markers} non-GBP marker(s); source amounts assumed GBP",
            "passed": markers == 0,
        })
    return checks
