# Data Directory

This directory contains the source dataset and the processed Excel workbooks used by the analytics workflows.

## Directory Structure

| Directory | Contents | Purpose |
|---|---|---|
| `raw/` | `orders_dataset.xlsx` | Original source workbook. |
| `processed/` | `orders_transformed.xlsx` | Transformed dataset produced by the ETL workflow. |
| `processed/` | `data_quality_profile.xlsx` | Data quality and profiling output. |
| `interim/` | `.gitkeep` | Reserved for intermediate data files; currently empty. |
| `samples/` | `.gitkeep` | Reserved for sample datasets; currently empty. |

## Source Workbook

The source workbook is:

`data/raw/orders_dataset.xlsx`

The ETL profiling script reads the `cleaned_orders` worksheet and produces the processed workbooks under `data/processed/`.

## Data Handling

- Preserve the original source workbook when running transformations.
- Use the processed workbooks as outputs of the ETL workflow.
- Do not overwrite source data with transformed data.
- Review data licensing and redistribution requirements before adding or replacing datasets.
- Do not store credentials or other secrets in data files.
- Keep intermediate and sample files in their designated directories.

## Related Scripts

- `scripts/etl_data_profiling.py` — ETL and data profiling workflow.
- `scripts/data_quality_checks.py` — data quality validation.
- `scripts/profile_dataset.py` — dataset profiling utility.
