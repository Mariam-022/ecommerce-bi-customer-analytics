"""Non-destructive profiling utilities for tabular source files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def profile_csv(path: Path) -> dict:
    """Return basic metadata for a CSV without modifying the source file."""
    frame = pd.read_csv(path)
    return {
        "file_name": path.name,
        "row_count": int(len(frame)),
        "column_count": int(len(frame.columns)),
        "columns": [
            {
                "name": str(column),
                "dtype": str(frame[column].dtype),
                "missing_count": int(frame[column].isna().sum()),
                "distinct_count": int(frame[column].nunique(dropna=True)),
            }
            for column in frame.columns
        ],
        "duplicate_row_count": int(frame.duplicated().sum()),
    }


def profile_directory(input_dir: Path) -> list[dict]:
    """Profile all CSV files directly inside a directory."""
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory does not exist: {input_dir}")

    paths = sorted(input_dir.glob("*.csv"))
    return [profile_csv(path) for path in paths]
