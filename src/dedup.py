"""Reusable key-level duplicate resolution.

After exact-row deduplication, rows sharing a business key are compared on a
normalised signature. Rows that agree after normalisation are the same record
and collapse to one deterministic winner; rows that disagree on a substantive
field are flagged as conflicts and retained for review, rather than silently
merged by row order.
"""
from __future__ import annotations

import pandas as pd


def resolve_key_duplicates(
    df: pd.DataFrame,
    key: str,
    sig_cols: list[str],
    conflict_col: str = "dedup_conflict",
) -> tuple[pd.DataFrame, list, int]:
    """Collapse same-key rows that agree; flag and keep conflicting rows.

    Returns:
        out: cleaned frame, one winner per agreeing key, all conflict rows kept.
        conflict_keys: business keys whose rows disagree after normalisation.
        collapsed: number of duplicate rows merged away (same-record pairs).
    """
    df = df.copy().reset_index(drop=True)
    df[conflict_col] = False
    keep_idx: list[int] = []
    conflict_keys: list = []
    collapsed = 0

    for kid, grp in df.groupby(key, sort=False):
        if len(grp) == 1:
            keep_idx.append(grp.index[0])
            continue

        signature = grp[sig_cols].astype(str).agg(tuple, axis=1)
        if signature.nunique() == 1:
            # Same record: keep the row with more non-null substantive fields;
            # ties break by source order so the result is deterministic.
            non_null = grp[sig_cols].notna().sum(axis=1)
            winner = non_null.sort_values(ascending=False).index[0]
            keep_idx.append(winner)
            collapsed += len(grp) - 1
        else:
            conflict_keys.append(kid)
            df.loc[grp.index, conflict_col] = True
            keep_idx.extend(grp.index.tolist())

    out = df.loc[keep_idx].reset_index(drop=True)
    return out, conflict_keys, collapsed
