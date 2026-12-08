# E-Commerce Business Intelligence & Customer Analytics

A modular analytics platform for transforming e-commerce operational data into trusted business intelligence, customer insights, and decision-support outputs.

## Overview

This repository contains the data engineering, analytical, data mining, and reporting components for an e-commerce analytics solution. It is organized around reusable business capabilities rather than academic submission stages.

The solution is designed to support:
- Reliable data ingestion, validation, and transformation.
- Analytical storage using a dimensional data warehouse.
- OLAP analysis and multidimensional business exploration.
- Exploratory and statistical analysis in Python.
- Customer segmentation, product association analysis, and sales forecasting.
- Interactive reporting through Streamlit/Plotly and Power BI.
- Evidence-based business insights and recommendations.

## Business context

The solution uses a fictional e-commerce retailer as its business context. Its purpose is to demonstrate how transactional data can support analysis of sales performance, customer purchasing behavior, product relationships, and operational outcomes.

## Data source

The selected source is the **E-Commerce Sample Database**:

<https://databasesample.com/datasets/ecommerce-sample-database>

The dataset has previously been described in project planning as a synthetic relational dataset containing 31 tables and 174 columns. These counts, the available files, and the exact schema must be checked against the final downloaded dataset release before implementation. See [`data/README.md`](data/README.md).

**Data handling rule:** preserve original raw files unchanged. Perform cleaning and standardization on separate working copies or through reproducible ETL transformations. Do not commit private, licensed, sensitive, or large raw data files.

## Solution architecture

```text
Source dataset
     |
     v
Raw / immutable source layer
     |
     v
Staging and data-quality validation
     |
     v
Clean / conformed data layer
     |
     v
Dimensional data warehouse
     |
     +------> SQL / OLAP analysis
     |
     +------> Python analysis and data mining
     |             |
     |             +--> Customer segmentation
     |             +--> Product association analysis
     |             +--> Sales forecasting
     |             +--> Return analysis (subject to label suitability)
     |
     +------> Streamlit + Plotly
     |
     +------> Power BI
                   |
                   v
        Business insights and recommendations
```

The physical table names, relationships, measures, and feature definitions are intentionally not hard-coded here. They must be derived from the verified source files and approved warehouse design.

## Repository structure

```text
ecommerce-bi-customer-analytics/
├── .github/                 # CI and contribution templates
├── config/                  # Non-secret configuration templates
├── data/                    # Data boundaries and dataset instructions
├── database/                # SQL Server schemas, ETL, warehouse, OLAP
├── docs/                    # Architecture, methodology, data dictionary
├── dashboards/              # Streamlit and Power BI deliverables
├── notebooks/               # Reproducible exploratory/model notebooks
├── reports/                 # Generated analytical and business reports
├── scripts/                 # Command-line utilities
├── src/ecommerce_analytics/ # Reusable Python package
└── tests/                   # Automated tests
```

## Technology

- Microsoft SQL Server
- Python
- Pandas and NumPy
- Scikit-learn
- MLxtend
- Statsmodels
- Streamlit and Plotly
- Power BI
- Git and GitHub

See [`pyproject.toml`](pyproject.toml) and [`requirements.txt`](requirements.txt) for Python dependencies.

## Quick start

### 1. Clone the repository

```bash
git clone <REPOSITORY_URL>
cd ecommerce-bi-customer-analytics
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .[dev]
```

### 4. Configure local environment

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Set local connection details in `.env`. Never commit `.env` or credentials.

### 5. Register and profile the dataset

Place permitted source CSV files under `data/raw/` locally. Keep the originals unchanged.

Run:

```bash
python scripts/profile_dataset.py --input-dir data/raw --output-dir reports/data-profiling
```

Review the generated file inventory and profiling outputs before designing table mappings or transformations.

### 6. Run tests

```bash
pytest
```

## Implementation sequence

1. Verify dataset release, file inventory, schema, and data licensing.
2. Profile source files and document relationships and data-quality issues.
3. Define business metrics and warehouse grain.
4. Implement staging, validation, transformation, and warehouse loading.
5. Implement and document the five OLAP operations: Slice, Dice, Roll-Up, Drill-Down, and Pivot.
6. Complete exploratory and statistical analysis in Python.
7. Implement and evaluate suitable data mining methods.
8. Build the Streamlit/Plotly and Power BI dashboards.
9. Convert validated findings into business recommendations.
10. Run end-to-end checks and prepare release documentation.

Detailed guidance is maintained under [`docs/`](docs/).

## Reproducibility and governance

- Keep raw source data immutable.
- Track transformations and metric definitions in version control.
- Separate development configuration from secrets.
- Record model parameters, evaluation metrics, and training data scope.
- Use chronological validation for forecasting.
- Prevent target leakage in predictive models.
- Do not interpret association as causation.
- Do not publish generated outputs containing personal or sensitive data.
- Do not commit large datasets or model binaries without an explicit storage decision.

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before creating a branch or pull request.

## License

No open-source license is asserted by this starter repository. Add a license only after confirming the ownership and redistribution rights for the project code and data.
