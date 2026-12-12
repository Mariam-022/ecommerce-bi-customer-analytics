# E-Commerce Sales & Customer Dashboard - BIDM Stage 6 (Streamlit + Plotly)
# Run from the project folder:  streamlit run dashboards/streamlit/app.py

import math
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="E-Commerce Dashboard", layout="wide")

PROJECT = Path(__file__).parents[2]
CSV_FILE = PROJECT / "reports" / "python_analysis" / "order_features.csv"

# SQL Server settings (Windows login). Change them if your server is different.
SERVER = r"localhost\SQLEXPRESS"
DATABASE = "NEW_DWH"
DRIVER = "ODBC Driver 17 for SQL Server"

SQL_QUERY = """
SELECT f.Order_ID AS order_id, c.Customer_ID AS customer_id,
       c.Customer_Segment AS customer_segment, p.Product_ID AS product_id,
       p.Category AS category, f.Price AS price, f.Quantity AS quantity, f.Sales AS sales,
       od.Full_Date AS order_date, sd.Full_Date AS shipping_date,
       o.Delivery_Status AS delivery_status, o.Payment_Method AS payment_method,
       o.Device_Type AS device_type, o.Channel AS channel,
       l.City AS city, l.State AS state
FROM dw.Fact_Sales f
JOIN dw.Dim_Customer c       ON f.Customer_Key = c.Customer_Key
JOIN dw.Dim_Product p        ON f.Product_Key = p.Product_Key
JOIN dw.Dim_Location l       ON f.Location_Key = l.Location_Key
JOIN dw.Dim_Order_Details o  ON f.Order_Detail_Key = o.Order_Detail_Key
JOIN dw.Dim_Date od          ON f.Order_Date_Key = od.Date_Key
LEFT JOIN dw.Dim_Date sd     ON f.Shipping_Date_Key = sd.Date_Key
"""

STATE_CODES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
    "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "Florida": "FL", "Georgia": "GA",
    "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA",
    "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH",
    "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN",
    "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}

STATUS_COLORS = {"Delivered": "#10b981", "Shipped": "#2563eb",
                 "Pending": "#f59e0b", "Returned": "#ef4444"}


# =====================================================================
# 1. LOAD DATA  (warehouse first, CSV if the warehouse is not available)
# =====================================================================
def read_warehouse():
    from urllib.parse import quote_plus

    from sqlalchemy import create_engine

    conn = (f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};"
            "Trusted_Connection=yes;TrustServerCertificate=yes;Connection Timeout=5")
    engine = create_engine("mssql+pyodbc:///?odbc_connect=" + quote_plus(conn))
    return pd.read_sql(SQL_QUERY, engine)


@st.cache_data
def load_data(use_warehouse):
    source = "CSV file (order_features.csv)"
    if use_warehouse:
        try:
            df = read_warehouse()
            source = "SQL Server warehouse (NEW_DWH)"
        except Exception:
            df = pd.read_csv(CSV_FILE)
            source = "CSV file (warehouse not reachable)"
    else:
        df = pd.read_csv(CSV_FILE)

    # Add the extra columns the dashboard needs
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["shipping_date"] = pd.to_datetime(df["shipping_date"])
    df["shipping_days"] = (df["shipping_date"] - df["order_date"]).dt.days
    df["Year"] = df["order_date"].dt.year.astype(str)
    df["Quarter"] = df["order_date"].dt.to_period("Q").astype(str)
    df["Month"] = df["order_date"].dt.to_period("M").astype(str)
    df["Week"] = df["order_date"].dt.to_period("W").dt.start_time.dt.date.astype(str)
    df["Day"] = df["order_date"].dt.date.astype(str)
    df["weekday"] = df["order_date"].dt.day_name()
    df["delivered"] = df["delivery_status"] == "Delivered"
    df["returned"] = df["delivery_status"] == "Returned"
    df["state_code"] = df["state"].map(STATE_CODES)
    return df, source


# =====================================================================
# 2. SIDEBAR FILTERS
# =====================================================================
st.sidebar.header("Filters")
use_warehouse = st.sidebar.toggle("Read from SQL Server warehouse", value=True)
df, source = load_data(use_warehouse)

if st.sidebar.button("Reset filters"):
    st.session_state.clear()
    st.rerun()

first_day, last_day = df["order_date"].min().date(), df["order_date"].max().date()
dates = st.sidebar.date_input("Order date", [first_day, last_day],
                              min_value=first_day, max_value=last_day, key="dates")
if len(dates) != 2:  # user has picked only the start date so far
    st.stop()
start, end = pd.Timestamp(dates[0]), pd.Timestamp(dates[1])

# label shown to the user -> column name in the data
FILTERS = {
    "Category": "category",
    "Customer segment": "customer_segment",
    "Channel": "channel",
    "Device": "device_type",
    "Payment method": "payment_method",
    "Delivery status": "delivery_status",
    "State": "state",
}

# Apply every filter except the date (empty selection = all)
filtered = df
for label, column in FILTERS.items():
    chosen = st.sidebar.multiselect(label, sorted(df[column].unique()), key=column)
    if chosen:
        filtered = filtered[filtered[column].isin(chosen)]

low, high = float(df["price"].min()), float(df["price"].max())
price = st.sidebar.slider("Unit price ($)", low, high, (low, high), key="price")
filtered = filtered[filtered["price"].between(price[0], price[1])]

# Current period, and the previous period of the same length (for KPI changes)
days = (end - start).days + 1
data = filtered[filtered["order_date"].between(start, end)]
prev = filtered[filtered["order_date"].between(start - pd.Timedelta(days=days),
                                                start - pd.Timedelta(days=1))]

st.sidebar.caption(f"Data source: {source}")

if data.empty:
    st.warning("No orders match these filters.")
    st.stop()


# =====================================================================
# 3. KPIs
# =====================================================================
def calc_kpis(d):
    orders = d["order_id"].nunique()
    return {
        "sales": d["sales"].sum(),
        "orders": orders,
        "aov": d["sales"].sum() / orders if orders else 0,
        "customers": d["customer_id"].nunique(),
        "units": d["quantity"].sum(),
        "ship_days": d["shipping_days"].mean() if orders else 0,
        "delivered": d["delivered"].mean() * 100 if orders else 0,
        "returned": d["returned"].mean() * 100 if orders else 0,
    }


def change(key, unit="%"):
    """Change from the previous period, or None if there is no previous data."""
    if prev.empty or before[key] == 0:
        return None
    if unit == "%":
        return f"{(now[key] / before[key] - 1) * 100:+.1f}%"
    return f"{now[key] - before[key]:+.2f}{unit}"


now, before = calc_kpis(data), calc_kpis(prev)

st.title("E-Commerce Sales & Customer Analytics")
st.caption(f"{len(data):,} order lines from {start:%d %b %Y} to {end:%d %b %Y}. "
           f"Changes compare with the previous {days} days.")

row1 = st.columns(4)
row1[0].metric("Total sales", f"${now['sales']:,.0f}", change("sales"), border=True)
row1[1].metric("Orders", f"{now['orders']:,}", change("orders"), border=True)
row1[2].metric("Avg order value", f"${now['aov']:,.2f}", change("aov"), border=True)
row1[3].metric("Customers", f"{now['customers']:,}", change("customers"), border=True)

row2 = st.columns(4)
row2[0].metric("Units sold", f"{now['units']:,}", change("units"), border=True)
row2[1].metric("Avg shipping days", f"{now['ship_days']:.2f}", change("ship_days", ""),
               delta_color="inverse", border=True)
row2[2].metric("Delivery rate", f"{now['delivered']:.1f}%", change("delivered", " pp"),
               border=True)
row2[3].metric("Return rate", f"{now['returned']:.1f}%", change("returned", " pp"),
               delta_color="inverse", border=True)


# =====================================================================
# 4. TABS
# =====================================================================
tab_trend, tab_products, tab_customers, tab_map, tab_ops, tab_data = st.tabs(
    ["Sales trend", "Products", "Customers", "Geography", "Operations", "Data"])

# ---------- Sales trend: roll-up / drill-down on the time levels ----------
with tab_trend:
    c1, c2, c3 = st.columns(3)
    measure = c1.selectbox("Measure", ["Sales", "Orders", "Units"])
    level = c2.selectbox("Time level (roll-up / drill-down)",
                         ["Year", "Quarter", "Month", "Week", "Day"], index=2)
    split = c3.selectbox("Break down by", ["None"] + list(FILTERS)[:5])

    measure_col = {"Sales": "sales", "Orders": "order_id", "Units": "quantity"}[measure]
    how = "nunique" if measure == "Orders" else "sum"
    group = [level] if split == "None" else [level, FILTERS[split]]
    color = None if split == "None" else FILTERS[split]

    trend = data.groupby(group)[measure_col].agg(how).reset_index(name=measure)
    if level in ["Year", "Quarter"]:
        fig = px.bar(trend, x=level, y=measure, color=color, barmode="group")
    else:
        fig = px.line(trend, x=level, y=measure, color=color, markers=True)
    st.plotly_chart(fig.update_layout(title=f"{measure} by {level}"))

    c1, c2 = st.columns(2)
    by_channel = data.groupby("channel")["sales"].sum().reset_index()
    c1.plotly_chart(px.pie(by_channel, names="channel", values="sales", hole=0.5,
                           title="Sales share by channel"))

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    by_day = data.groupby("weekday")["sales"].sum().reindex(weekdays).reset_index()
    c2.plotly_chart(px.bar(by_day, x="weekday", y="sales", title="Sales by day of week"))

# ---------- Products: click a category to drill into its products ----------
with tab_products:
    by_cat = data.groupby("category")["sales"].sum().reset_index().sort_values("sales")
    fig = px.bar(by_cat, x="sales", y="category", orientation="h",
                 title="Sales by category (click a bar to see its products)")
    click = st.plotly_chart(fig, on_select="rerun", selection_mode="points", key="cat_click")

    clicked = click.selection.points
    category = clicked[0]["y"] if clicked else None
    products = data[data["category"] == category] if category else data
    top_n = st.slider("Number of top products", 5, 30, 10)
    top = (products.groupby("product_id")["sales"].sum()
           .nlargest(top_n).reset_index().sort_values("sales"))
    top["product"] = "Product " + top["product_id"].astype(str)
    st.plotly_chart(px.bar(top, x="sales", y="product", orientation="h",
                           title=f"Top {top_n} products - {category or 'all categories'}"))

    pivot1 = data.pivot_table(index="category", columns="customer_segment",
                              values="sales", aggfunc="sum")
    st.plotly_chart(px.imshow(pivot1, text_auto=".3s", color_continuous_scale="Blues",
                              title="Pivot: category x customer segment"))

# ---------- Customers: simple RFM scoring ----------
with tab_customers:
    last_date = data["order_date"].max()
    rfm = data.groupby("customer_id").agg(
        recency=("order_date", lambda d: (last_date - d.max()).days),
        frequency=("order_id", "nunique"),
        monetary=("sales", "sum"),
        segment=("customer_segment", "first"),
    ).reset_index()

    # Score each customer 1-5 (5 = best) by their percentile rank
    rfm["R"] = (rfm["recency"].rank(pct=True, ascending=False) * 5).apply(math.ceil)
    rfm["F"] = (rfm["frequency"].rank(pct=True) * 5).apply(math.ceil)

    def rfm_group(row):
        if row["R"] >= 4 and row["F"] >= 4:
            return "Champions"
        if row["F"] >= 4:
            return "Loyal"
        if row["R"] >= 4:
            return "Recent"
        if row["R"] <= 2 and row["F"] >= 3:
            return "At risk"
        if row["R"] <= 2:
            return "Hibernating"
        return "Needs attention"

    rfm["group"] = rfm.apply(rfm_group, axis=1)

    top10_share = rfm["monetary"].nlargest(len(rfm) // 10).sum() / rfm["monetary"].sum()
    k = st.columns(4)
    k[0].metric("Customers", f"{len(rfm):,}", border=True)
    k[1].metric("Avg orders per customer", f"{rfm['frequency'].mean():.1f}", border=True)
    k[2].metric("Avg revenue per customer", f"${rfm['monetary'].mean():,.0f}", border=True)
    k[3].metric("Revenue from top 10% customers", f"{top10_share:.1%}", border=True)

    c1, c2 = st.columns(2)
    groups = rfm.groupby("group").agg(customers=("customer_id", "count"),
                                      revenue=("monetary", "sum")).reset_index()
    c1.plotly_chart(px.bar(groups.sort_values("revenue", ascending=False), x="group",
                           y="revenue", text="customers",
                           title="Revenue by RFM group (labels = number of customers)"))
    c2.plotly_chart(px.scatter(rfm, x="frequency", y="monetary", color="group",
                               log_x=True, log_y=True, hover_data=["customer_id"],
                               title="Frequency vs revenue per customer"))

    c1, c2 = st.columns(2)
    by_seg = data.groupby("customer_segment")["sales"].sum().reset_index()
    c1.plotly_chart(px.bar(by_seg, x="customer_segment", y="sales",
                           title="Sales by customer segment"))
    c2.plotly_chart(px.histogram(rfm, x="recency", nbins=40,
                                 title="Days since last purchase"))

    st.write("**Top 15 customers by revenue**")
    st.dataframe(rfm.nlargest(15, "monetary"), hide_index=True)

# ---------- Geography ----------
with tab_map:
    by_state = data.groupby(["state", "state_code"]).agg(
        Sales=("sales", "sum"),
        Orders=("order_id", "nunique"),
        Return_rate=("returned", "mean"),
        Shipping_days=("shipping_days", "mean"),
    ).reset_index()
    by_state["Avg_order_value"] = by_state["Sales"] / by_state["Orders"]

    map_measure = st.selectbox("Map measure", ["Sales", "Orders", "Avg_order_value",
                                               "Return_rate", "Shipping_days"])
    fig = px.choropleth(by_state, locations="state_code", locationmode="USA-states",
                        scope="usa", color=map_measure, hover_name="state",
                        color_continuous_scale="Blues", title=f"{map_measure} by state")

    # Label on each state: state code + value
    if map_measure in ["Sales", "Avg_order_value"]:
        values = by_state[map_measure].apply(
            lambda v: f"${v / 1000:,.0f}K" if v >= 1000 else f"${v:,.0f}")
    elif map_measure == "Return_rate":
        values = (by_state[map_measure] * 100).round(1).astype(str) + "%"
    elif map_measure == "Shipping_days":
        values = by_state[map_measure].round(1).astype(str)
    else:
        values = by_state[map_measure].astype(str)
    # White text on dark (high-value) states, black text on light ones
    middle = (by_state[map_measure].min() + by_state[map_measure].max()) / 2
    text_colors = ["white" if v > middle else "black" for v in by_state[map_measure]]
    fig.add_scattergeo(locations=by_state["state_code"], locationmode="USA-states",
                       text=by_state["state_code"] + "<br>" + values, mode="text",
                       textfont=dict(size=10, color=text_colors), hoverinfo="skip")
    st.plotly_chart(fig.update_layout(height=600))

    c1, c2 = st.columns(2)
    top_states = by_state.nlargest(10, map_measure).sort_values(map_measure)
    c1.plotly_chart(px.bar(top_states, x=map_measure, y="state", orientation="h",
                           title=f"Top 10 states - {map_measure}"))
    top_cities = (data.groupby(["city", "state"])["sales"].sum()
                  .nlargest(10).reset_index())
    c2.write("**Top 10 cities by sales**")
    c2.dataframe(top_cities, hide_index=True)

# ---------- Operations ----------
with tab_ops:
    c1, c2 = st.columns(2)
    status = data["delivery_status"].value_counts().reset_index()
    c1.plotly_chart(px.pie(status, names="delivery_status", values="count", hole=0.5,
                           color="delivery_status", color_discrete_map=STATUS_COLORS,
                           title="Orders by delivery status"))
    by_pay = data.groupby("payment_method")["sales"].sum().reset_index()
    c2.plotly_chart(px.bar(by_pay, x="payment_method", y="sales",
                           title="Sales by payment method"))

    compare = st.selectbox("Compare delivery status by", list(FILTERS)[:5])
    col = FILTERS[compare]
    mix = pd.crosstab(data[col], data["delivery_status"], normalize="index") * 100
    st.plotly_chart(px.bar(mix, color_discrete_map=STATUS_COLORS, text_auto=".1f",
                           title=f"Delivery status by {compare} (%)"))

    pivot3 = data.pivot_table(index="device_type", columns="channel",
                              values="sales", aggfunc="sum")
    st.plotly_chart(px.imshow(pivot3, text_auto=".3s", color_continuous_scale="Blues",
                              title="Pivot: device x channel"))

# ---------- Data table + download ----------
with tab_data:
    st.write(f"**{len(data):,} filtered order lines**")
    st.dataframe(data, hide_index=True)
    st.download_button("Download as CSV", data.to_csv(index=False),
                       file_name="filtered_orders.csv")
