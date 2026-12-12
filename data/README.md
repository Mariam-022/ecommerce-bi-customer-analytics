# Data Directory

## Directory policy

- `raw/`: original downloaded files; immutable and not committed by default.
- `interim/`: temporary intermediate data; local by default.
- `processed/`: validated analytical extracts; commit only safe, small, approved samples.
- `samples/`: deliberately minimized, non-sensitive examples for tests and documentation.

## Setup

1. Obtain the dataset from the registered source.
2. Confirm redistribution and licensing terms.
3. Place original files under `data/raw/`.
4. Do not rename, edit, or overwrite original files until their inventory is recorded.
5. Run the profiling utility.
6. Record exact filenames, columns, types, row counts, and relationships in `docs/data/`.

Do not commit full source datasets unless redistribution is permitted and repository storage is appropriate.
