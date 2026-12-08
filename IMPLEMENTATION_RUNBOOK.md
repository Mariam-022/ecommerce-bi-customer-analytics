# Repository Implementation Runbook

This runbook explains how to turn the starter repository into the working project.

## Step 1 — Create the remote repository

Create a private GitHub repository named `ecommerce-bi-customer-analytics`.
Do not initialize it with extra files if you intend to push this complete local scaffold.

## Step 2 — Extract and inspect the scaffold

Extract the ZIP. Open the extracted `ecommerce-bi-customer-analytics` folder in VS Code.
Review `README.md`, `.gitignore`, `.env.example`, and `docs/` before publishing.

## Step 3 — Verify the final dataset

Download the selected E-Commerce Sample Database release. Check the source terms.
Place the original permitted CSVs in `data/raw/` locally. Do not alter them.

Run the profiler:

```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
pip install -e .
python scripts/profile_dataset.py --input-dir data/raw --output-dir reports/data-profiling
```

Review `reports/data-profiling/csv_profile.json`. Then create the verified file inventory, data dictionary, and relationship register. The current scaffold intentionally does not assume source column names.

## Step 4 — Confirm business definitions and grain

Before SQL development, document:
- Business process represented by each fact table.
- Exact grain of each fact table.
- Measures and additive behavior.
- Dimension keys and hierarchies.
- Date roles.
- Return and cancellation treatment.
- KPI definitions and exclusions.

## Step 5 — Implement SQL Server layers

Create a development database. Run `database/schemas/00_create_schemas.sql`.
Then implement source-specific staging, clean, warehouse, and audit objects using the verified data dictionary. Add repeatable ETL scripts and reconciliation checks.

## Step 6 — Implement OLAP

Create and document all five required operations:
- Slice
- Dice
- Roll-Up
- Drill-Down
- Pivot

Record the selected server architecture and rationale in `docs/architecture/`.

## Step 7 — Implement Python analysis and mining

Use notebooks for exploration and `src/ecommerce_analytics/` for reusable logic.
Suggested analytical workflows:
- RFM customer segmentation with K-Means.
- Product association analysis with Apriori.
- Sales forecasting with a baseline comparison and chronological validation.
- Return prediction only if the final data provides a valid target at the correct grain.

Record feature definitions, training scope, parameters, evaluation metrics, and limitations.

## Step 8 — Build dashboards

Implement the Streamlit application in `dashboards/streamlit/`.
Build the Power BI report in `dashboards/power-bi/`.
Keep KPI definitions consistent with the warehouse and Python outputs.

## Step 9 — Publish team workflow

Add collaborators with least-privilege access. Protect `main`.
Each contributor creates a focused feature branch, commits changes, and opens a pull request. Require review before merging.

## Step 10 — Release review

Verify:
- A fresh clone can follow the setup instructions.
- SQL scripts run in documented order.
- Notebooks execute from a clean environment.
- Tests and CI pass.
- Both dashboards open and refresh as documented.
- Business insights link to traceable evidence.
- No secrets or restricted source data are committed.
- The release includes the required documentation and deliverables.
