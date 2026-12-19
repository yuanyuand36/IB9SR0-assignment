"""Regenerate this student's raw dataset into data/raw.

The generator is the module's own `generate_library_data_by_id.py` (copied
unmodified into scripts/). Re-running it with the same student ID always
re-creates the same dataset, so the raw files can be rebuilt from scratch.

Usage:
    PYTHONPATH=src python scripts/regenerate_raw.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from generate_library_data_by_id import generate  # noqa: E402
from config.settings import STUDENT_ID, RAW_DIR  # noqa: E402


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_dir, variant = generate(STUDENT_ID, out_dir=str(RAW_DIR), quiet=True)
    print(f"Generated variant {variant} dataset for {STUDENT_ID} -> {out_dir}")


if __name__ == "__main__":
    main()
