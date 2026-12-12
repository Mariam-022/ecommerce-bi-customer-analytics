# Streamlit Dashboard — Stage 6 (Python)

An interactive Streamlit + Plotly dashboard built on the `NEW_DWH` star schema. All the code is in `app.py`.

## Run

From the project folder:

```powershell
pip install -r requirements.txt
streamlit run dashboards/streamlit/app.py
```

## Data source

- **SQL Server `NEW_DWH`:** used by default. The dashboard reads `dw.Fact_Sales` joined to its dimensions, the same source as the OLAP queries and Power BI.
- **CSV fallback:** `reports/python_analysis/order_features.csv`. Used automatically if SQL Server can't be reached, or when the sidebar toggle is off.

The sidebar shows which source is in use. To use a different server, change `SERVER`, `DATABASE` or `DRIVER` at the top of `app.py`.

## Features

- **Filters:** date range, category, customer segment, channel, device, payment method, delivery status, state and unit price, plus a reset button. Leave a filter empty to include everything.
- **KPIs:** sales, orders, average order value, customers, units sold, shipping days, delivery rate and return rate. Each KPI shows its change from the previous period of the same length.
- **Tabs:**

| Tab | Contents |
|---|---|
| Sales trend | Time level Year / Quarter / Month / Week / Day (roll-up and drill-down), choice of measure, breakdown by a dimension, channel share, day of week |
| Products | Click a category bar to see its top products, category × segment pivot heatmap |
| Customers | RFM groups, frequency vs revenue, revenue share of the top 10% of customers, top customers |
| Geography | US map labeled with each state's code and value (measure is selectable), top states, top cities |
| Operations | Delivery status, delivery status by dimension, payment methods, device × channel pivot |
| Data | Filtered rows with a CSV download |
