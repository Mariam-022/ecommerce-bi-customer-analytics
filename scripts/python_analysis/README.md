# Python Analysis Pipeline

This directory contains the Python analysis pipeline for processing e-commerce order data and generating analytical outputs.

## Files

| File | Purpose |
|---|---|
| `analysis_pipeline.py` | Main analysis pipeline. |
| `requirements.txt` | Pipeline dependencies. |

## Installation

From the repository root:

```powershell
pip install -r scripts/python_analysis/requirements.txt
```

## Data Sources

The pipeline supports two input sources:

### Excel (Default)

- Source: `data/raw/orders_dataset.xlsx`
- Worksheet: `cleaned_orders`

Run the pipeline:

```powershell
python scripts/python_analysis/analysis_pipeline.py
```

### SQL Server (Optional)

The pipeline can alternatively load data from the `NEW_DWH` SQL Server database.

```powershell
python scripts/python_analysis/analysis_pipeline.py --source sqlserver
```

Default connection settings:
- Server: `localhost\SQLEXPRESS`
- Database: `NEW_DWH`
- ODBC driver: `ODBC Driver 17 for SQL Server`

SQL Server mode requires the relevant fact and dimension tables to exist and be populated.

## Analysis

The pipeline performs:
- Data quality checks and validation.
- Order feature engineering and customer RFM-style feature generation.
- Numeric and categorical descriptive summaries.
- IQR-based outlier analysis.
- Spearman correlation analysis.
- Kruskal-Wallis tests for numeric comparisons.
- Chi-square tests for categorical associations.
- Monthly, category, channel, and state aggregations.

## Output

By default, results are saved to:

`reports/python_analysis/`

Generated outputs include:
- Order and customer feature CSV files.
- Data quality and descriptive summary CSV files.
- Outlier, correlation, and statistical test results.
- Aggregation CSV files.
- `python_analysis_tables.xlsx`
- Analysis visualization PNG files.
- `run_summary.json`

The output directory is created automatically when needed.

## Execution Notes

- Run commands from the repository root.
- Excel is the default source; SQL Server is optional.
- SQL Server mode requires a compatible ODBC driver and database access.
- Review generated results before interpreting them.
