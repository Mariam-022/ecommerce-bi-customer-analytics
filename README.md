# E-Commerce BI & Customer Analytics

An end-to-end Business Intelligence and Customer Analytics project built using a synthetic e-commerce dataset. The project integrates data preparation, exploratory data analysis, customer segmentation, association analysis, SQL Server OLAP queries, and interactive dashboards to generate meaningful business insights.

## Business Questions

This project explores the following business questions:

- How do sales performance and revenue trends change over time?
- Which product categories and sales channels contribute most to revenue?
- What patterns can be identified in customer purchasing behavior?
- Can customers be grouped into meaningful behavioral segments?
- Are there statistically significant relationships between the product categories customers purchase?

## Dataset at a Glance

| Measure | Value |
|---|---:|
| Total Orders | 10,000 |
| Total Customers | 2,713 |
| Total Products | 999 |
| Product Categories | 6 |
| Observation Period | 2024-04-20 to 2025-04-19 |
| Total Sales | 5,334,932.86 |
| Average Order Value | 533.49 |

*Average Order Value (AOV) is calculated by dividing total sales by the total number of orders.*

**Dataset Note:** The dataset is synthetic and intended for analytical and demonstration purposes. It does not represent actual commercial transactions or real customer behavior.

## Project Structure

```text
.
├── .github/                   # CI workflows and contribution templates
├── dashboards/
│   ├── power-bi/              # Power BI documentation
│   └── streamlit/             # Streamlit dashboard application
├── data/                      # Raw, interim, and processed datasets
├── database/
│   └── schemas/               # SQL Server schema and OLAP scripts
├── docs/                      # Architecture, data, and analytics documentation
├── models/
│   ├── association_analysis/  # Association analysis implementation
│   └── customer_segmentation/ # Customer segmentation implementation
├── notebooks/                 # Exploratory analysis notebooks
├── Power Bi/                  # Power BI project file
├── reports/                   # Generated analytical outputs and reports
├── scripts/                   # ETL, data quality, and analysis scripts
├── src/
│   └── ecommerce_analytics/   # Python package
├── tests/                     # Automated tests
├── CONTRIBUTING.md
├── Final Report.pdf
├── pyproject.toml
└── requirements.txt
```

## Technology Stack

| Area | Technologies |
|---|---|
| Programming & Analysis | Python, pandas, NumPy, SciPy |
| Machine Learning & Statistics | scikit-learn, mlxtend, statsmodels |
| Data Visualization | Matplotlib, Seaborn, Plotly |
| Interactive Dashboards | Streamlit, Microsoft Power BI |
| Database & Connectivity | Microsoft SQL Server, SQLAlchemy, pyodbc |
| Testing & Code Quality | pytest, Ruff |
| Version Control & CI/CD | Git, GitHub Actions |

## Installation

**Prerequisites:** Python 3.10 or later.

### 1. Clone the Repository

```bash
git clone https://github.com/Mariam-022/ecommerce-bi-customer-analytics.git
cd ecommerce-bi-customer-analytics
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment:

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e ".[dev]"
```

## Usage

Run all commands from the project root directory.

### 1. Data Preparation and Quality Checks

```bash
python scripts/etl_data_profiling.py
python scripts/data_quality_checks.py
```

The ETL script reads the `cleaned_orders` worksheet from `data/raw/orders_dataset.xlsx` and generates:

- `orders_transformed.xlsx`
- `data_quality_profile.xlsx`

Both outputs are saved in `data/processed/`.

The data quality script performs validation checks on the transformed dataset.

### 2. Exploratory Data Analysis and Statistical Analysis

```bash
python scripts/python_analysis/analysis_pipeline.py
```

The analysis pipeline reads the Excel dataset by default and generates analytical outputs, including:

- Descriptive statistics and data summaries.
- Sales aggregations by category, channel, state, and month.
- Customer and order-level analytical features.
- Correlation analysis.
- Statistical tests.
- Data quality and outlier summaries.
- Visualizations and consolidated analytical tables.

Outputs are saved in `reports/python_analysis/`.

**Optional: SQL Server as the data source**

```bash
python scripts/python_analysis/analysis_pipeline.py --source sqlserver
```

The default SQL Server configuration is:

| Parameter | Default |
|---|---|
| Server | `localhost\SQLEXPRESS` |
| Database | `NEW_DWH` |
| ODBC Driver | `ODBC Driver 17 for SQL Server` |

Use `--help` to view the available command-line arguments and configuration options.

### 3. Customer Segmentation

```bash
python -m models.customer_segmentation.pipeline
```

The customer segmentation pipeline applies K-Means clustering to customer-level behavioral features to identify distinct purchasing patterns.

The executed pipeline produced five customer clusters from 2,713 customers.

**Evaluation Results:**

| Metric | Result |
|---|---:|
| Number of Clusters | 5 |
| Silhouette Score | 0.3288 |
| Davies-Bouldin Index | 0.9730 |
| Calinski-Harabasz Index | 1967.0490 |

The silhouette score indicates moderate cluster separation, meaning that some overlap exists between customer groups.

**Generated Outputs:**

Saved in `reports/customer_segmentation/`:

| File | Description |
|---|---|
| `customer_segments.csv` | Customer-level cluster assignments |
| `evaluation_metrics.csv` | Clustering evaluation metrics |
| `cluster_distribution.csv` | Customer counts and proportions per cluster |
| `segment_profile.csv` | Behavioral and business profiles of the clusters |

*Note: `segment_profile.csv` is generated locally but is currently not tracked in Git.*

### 4. Association Analysis

Run the following command to generate the association analysis reports:

```bash
python -c "from models.association_analysis.reporting import generate_association_reports; results = generate_association_reports(r'data/processed/orders_transformed.xlsx'); print(results['summary'].to_string(index=False))"
```

The analysis investigates relationships between product categories purchased by customers, with customers grouped according to their purchase frequency.

**Analytical Approach:**

- Customer-level category baskets rather than same-order product combinations.
- Frequency-based customer segmentation.
- Association rule mining.
- Statistical validation using Chi-square or Fisher's exact tests, as appropriate.
- Benjamini-Hochberg false-discovery-rate correction.
- Held-out customer validation and rule stability analysis.

**Key Findings:**

| Measure | Result |
|---|---:|
| Discovered Rules | 260 |
| Statistically Testable Rules | 230 |
| FDR-Significant Rules | 6 |
| Significant Positive Associations | 0 |

Six rules were statistically significant after false-discovery-rate correction, and all six showed negative associations in the held-out customer data.

No statistically significant positive associations were identified. Therefore, the results do not establish reliable product-bundling or cross-selling opportunities.

**Important Methodological Note:** Each source order contains only one product. Consequently, conventional same-order market-basket analysis is not applicable. The implementation instead examines customer-level category purchasing patterns across multiple orders.

Generated reports are saved in `reports/association_analysis/`.

## SQL Server and OLAP

SQL Server scripts are located in `database/schemas/`.

| Script | Description |
|---|---|
| `00_create_schemas.sql` | Creates the `staging`, `clean`, `dw`, and `audit` schemas |
| `OLAP_Queries.sql` | Creates the `dw.vw_Sales_Cube` view and demonstrates OLAP operations |

The OLAP queries demonstrate:

- Slice and Dice
- Roll-up and Drill-down
- Pivot
- CUBE

An optional columnstore index definition is also included as commented-out SQL and is not executed by default.

**Warehouse Prerequisite:** The repository does not include the scripts required to create and populate the fact and dimension tables. The OLAP queries assume that the required warehouse tables already exist in the `NEW_DWH` database.

## Interactive Dashboards

### Streamlit Dashboard

**Live Application:** [E-Commerce BI & Customer Analytics](https://ecommerce-bi-customer-analytics.streamlit.app/)

Run the dashboard locally:

```bash
pip install -r dashboards/streamlit/requirements.txt
streamlit run dashboards/streamlit/app.py
```

The application attempts to retrieve data from the SQL Server warehouse first. If the warehouse is unavailable, it falls back to the generated CSV file:

`reports/python_analysis/order_features.csv`

**Dashboard Sections:**

- Sales Trends
- Product Analysis
- Customer Analysis
- Geographic Analysis
- Operations
- Data Overview

For additional setup information, see the [Streamlit Dashboard Guide](dashboards/streamlit/README.md).

### Power BI Dashboard

The Power BI project is available at:

`Power Bi/ProjectPowerbi.pbix`

Open the file using Microsoft Power BI Desktop to explore the interactive reports.

## Testing and Code Quality

The project includes automated tests covering key analytical components and validation logic.

Run the test suite:

```bash
python -m pytest -v
```

Run code quality checks:

```bash
ruff check .
```

**Continuous Integration:** GitHub Actions automatically runs the configured tests and code quality checks on pushes and pull requests targeting the `main` branch.

## Documentation

Additional project documentation is available in the [`docs/`](docs/) directory.

It includes:

- Solution overview.
- Requirements traceability.
- Architecture decisions.
- Data quality policy.
- Dataset register.
- Model evaluation policy.
- Data dictionary and metric definition templates.

Some documentation files are provided as templates for future extension.

## Project Limitations

- The dataset is synthetic and does not represent real-world commercial activity.
- The repository does not include the complete SQL Server warehouse creation and loading process.
- Sales forecasting and return prediction are outside the implemented project scope.
- Association analysis identifies statistical relationships, not causal effects.
- Customer segmentation results depend on the selected features and clustering configuration.

## Contributing

Contributions, suggestions, and improvements are welcome.

Please review the [Contributing Guidelines](CONTRIBUTING.md) before submitting changes.

## License

No open-source license has currently been assigned to this repository. Redistribution and reuse permissions should be clarified before a license is added.