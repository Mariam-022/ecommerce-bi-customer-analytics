# Streamlit Dashboard

Interactive Streamlit and Plotly dashboard for e-commerce analytics.

## Live Dashboard

[Open the deployed dashboard](https://ecommerce-bi-customer-analytics.streamlit.app/)

## Run Locally

From the repository root:

```powershell
pip install -r dashboards/streamlit/requirements.txt
streamlit run dashboards/streamlit/app.py
```

## Data Sources

- **SQL Server:** Uses the NEW_DWH database and its fact and dimension tables. Selected by default.
- **CSV fallback:** Uses reports/python_analysis/order_features.csv when selected in the sidebar or when warehouse loading fails.

Default SQL Server settings:
- Server: localhost\SQLEXPRESS
- Database: NEW_DWH
- Driver: ODBC Driver 17 for SQL Server

## Dashboard Features

- Sales trends and KPIs
- Product and category analysis
- Customer segmentation and RFM analysis
- Geographic analysis
- Delivery and operational analysis
- Filtered data with CSV download

## Requirements

Dependencies are listed in dashboards/streamlit/requirements.txt.
