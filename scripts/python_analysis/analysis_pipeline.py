"""
BIDM Python Analysis Pipeline
============================
Runs reproducible data-quality checks, EDA, statistical analysis, and feature
engineering for the BIDM orders dataset.

Expected Excel source workbook for local testing only:
    Data/Source/orders_dataset.xlsx
Expected source sheet:
    cleaned_orders

Required project source:
    SQL Server localhost\\SQLEXPRESS, database NEW_DWH, schema dw

Run from the project root:
    python python_analysis/analysis_pipeline.py

Or provide explicit paths:
    python python_analysis/analysis_pipeline.py \
        --source sqlserver \
        --output Output/python_analysis

For Excel-only testing:
    python python_analysis/analysis_pipeline.py \
        --source excel \
        --input Data/Source/orders_dataset.xlsx \
        --output Output/python_analysis

Outputs:
    - CSV tables for profiling, statistical tests, aggregations, and features
    - PNG figures for EDA
    - Excel workbook containing the main analytical tables
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

REQUIRED_COLUMNS = {
    "order_id",
    "customer_id",
    "customer_segment",
    "product_id",
    "category",
    "price",
    "quantity",
    "sales",
    "order_date",
    "shipping_date",
    "delivery_status",
    "payment_method",
    "device_type",
    "channel",
    "street",
    "city",
    "state",
    "zip",
}

NUMERIC_COLUMNS = ["price", "quantity", "sales"]
CATEGORICAL_COLUMNS = [
    "customer_segment",
    "category",
    "delivery_status",
    "payment_method",
    "device_type",
    "channel",
    "state",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="BIDM EDA and feature engineering pipeline")
    parser.add_argument(
        "--source",
        choices=["sqlserver", "excel"],
        default="sqlserver",
        help="Data source. SQL Server is the required project source; Excel is for testing only.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("Data/Source/orders_dataset.xlsx"),
        help="Path to the source Excel workbook",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("Output/python_analysis"),
        help="Directory for analytical outputs",
    )
    parser.add_argument("--server", default=r"localhost\SQLEXPRESS", help="SQL Server instance")
    parser.add_argument("--database", default="NEW_DWH", help="SQL Server database")
    parser.add_argument(
        "--driver", default="ODBC Driver 17 for SQL Server", help="Installed ODBC driver name"
    )
    parser.add_argument(
        "--sql-user", default=None, help="SQL login; omit for Windows Authentication"
    )
    parser.add_argument(
        "--sql-password", default=None, help="SQL password; do not save it in the script"
    )
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def load_and_validate(input_path: Path) -> pd.DataFrame:
    if not input_path.exists():
        raise FileNotFoundError(f"Input workbook not found: {input_path.resolve()}")

    workbook = pd.ExcelFile(input_path)
    if "cleaned_orders" not in workbook.sheet_names:
        raise ValueError(
            "The workbook must contain a 'cleaned_orders' sheet. "
            f"Available sheets: {workbook.sheet_names}"
        )

    df = pd.read_excel(input_path, sheet_name="cleaned_orders")
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    # Make a defensive copy and normalize data types.
    df = df.copy()
    for column in ["order_date", "shipping_date"]:
        df[column] = pd.to_datetime(df[column], errors="coerce")
    for column in ["price", "quantity", "sales", "customer_id", "product_id"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    if df[["order_date", "shipping_date"]].isna().any().any():
        raise ValueError("Invalid or missing dates were found after parsing.")
    if df[NUMERIC_COLUMNS].isna().any().any():
        raise ValueError("Invalid or missing numeric values were found.")

    return df


def load_from_sql_server(
    server: str,
    database: str,
    driver: str,
    sql_user: str | None = None,
    sql_password: str | None = None,
) -> pd.DataFrame:
    """Read one row per Fact_Sales record from the NEW_DWH star schema."""
    try:
        from urllib.parse import quote_plus

        from sqlalchemy import create_engine, text
    except ImportError as exc:
        raise RuntimeError(
            "SQL Server mode requires sqlalchemy and pyodbc. "
            "Run: pip install -r python_analysis\\requirements.txt"
        ) from exc

    odbc_parts = [f"DRIVER={{{driver}}}", f"SERVER={server}", f"DATABASE={database}"]
    if sql_user and sql_password:
        odbc_parts.extend([f"UID={sql_user}", f"PWD={sql_password}"])
    else:
        odbc_parts.append("Trusted_Connection=yes")
    connection_string = ";".join(odbc_parts)
    engine = create_engine(
        "mssql+pyodbc:///?odbc_connect=" + quote_plus(connection_string),
        future=True,
    )
    query = text("""
        SELECT
            f.Order_ID AS order_id,
            c.Customer_ID AS customer_id,
            c.Customer_Segment AS customer_segment,
            p.Product_ID AS product_id,
            p.Category AS category,
            f.Price AS price,
            f.Quantity AS quantity,
            f.Sales AS sales,
            od.Full_Date AS order_date,
            sd.Full_Date AS shipping_date,
            o.Delivery_Status AS delivery_status,
            o.Payment_Method AS payment_method,
            o.Device_Type AS device_type,
            o.Channel AS channel,
            l.Street AS street,
            l.City AS city,
            l.State AS state,
            l.Zip AS zip
        FROM dw.Fact_Sales AS f
        INNER JOIN dw.Dim_Customer AS c ON f.Customer_Key = c.Customer_Key
        INNER JOIN dw.Dim_Product AS p ON f.Product_Key = p.Product_Key
        INNER JOIN dw.Dim_Location AS l ON f.Location_Key = l.Location_Key
        INNER JOIN dw.Dim_Order_Details AS o ON f.Order_Detail_Key = o.Order_Detail_Key
        INNER JOIN dw.Dim_Date AS od ON f.Order_Date_Key = od.Date_Key
        LEFT JOIN dw.Dim_Date AS sd ON f.Shipping_Date_Key = sd.Date_Key
        ORDER BY f.Sales_Key;
    """)
    logging.info("Reading Fact_Sales and dimensions from %s.%s", server, database)
    with engine.connect() as connection:
        df = pd.read_sql(query, connection)
    if df.empty:
        raise ValueError("The warehouse query returned zero rows. Check ETL/load status.")
    # SQL Server drivers can return DATE/DATETIME columns as object/string
    # values on some Python/pandas/ODBC combinations. Normalize them before
    # any .dt operations in feature engineering.
    for column in ["order_date", "shipping_date"]:
        df[column] = pd.to_datetime(df[column], errors="coerce")
    for column in ["price", "quantity", "sales", "customer_id", "product_id"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    if df[["order_date", "shipping_date"]].isna().any().any():
        raise ValueError("The warehouse returned invalid or missing order/shipping dates.")
    if df[NUMERIC_COLUMNS].isna().any().any():
        raise ValueError("The warehouse returned invalid or missing numeric values.")
    return df


def quality_checks(df: pd.DataFrame) -> pd.DataFrame:
    sales_expected = df["price"] * df["quantity"]
    checks = [
        ("row_count", len(df), "informational"),
        ("column_count", len(df.columns), "informational"),
        ("duplicate_full_rows", int(df.duplicated().sum()), "must be 0"),
        ("duplicate_order_id", int(df["order_id"].duplicated().sum()), "must be 0"),
        ("missing_cells", int(df.isna().sum().sum()), "must be 0"),
        (
            "sales_formula_mismatches",
            int((~np.isclose(df["sales"], sales_expected, rtol=0, atol=0.01)).sum()),
            "must be 0",
        ),
        (
            "shipping_before_order",
            int((df["shipping_date"] < df["order_date"]).sum()),
            "must be 0",
        ),
        ("non_positive_price", int((df["price"] <= 0).sum()), "must be 0"),
        ("non_positive_quantity", int((df["quantity"] <= 0).sum()), "must be 0"),
    ]
    result = pd.DataFrame(checks, columns=["check", "value", "expected"])
    result["passed"] = result.apply(
        lambda row: True if row["expected"] == "informational" else row["value"] == 0,
        axis=1,
    )
    return result


def engineer_order_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create row-level analytical features without using target leakage."""
    out = df.copy()
    out["shipping_days"] = (out["shipping_date"] - out["order_date"]).dt.days.astype("Int64")
    out["order_year"] = out["order_date"].dt.year.astype("int16")
    out["order_month"] = out["order_date"].dt.month.astype("int8")
    out["order_quarter"] = out["order_date"].dt.quarter.astype("int8")
    out["order_week"] = out["order_date"].dt.isocalendar().week.astype("int8")
    out["order_day"] = out["order_date"].dt.day.astype("int8")
    out["order_day_name"] = out["order_date"].dt.day_name()
    out["is_weekend"] = (out["order_date"].dt.day_of_week >= 5).astype("int8")
    out["is_high_value_order"] = (out["sales"] >= out["sales"].quantile(0.75)).astype("int8")
    out["price_band"] = pd.qcut(
        out["price"], q=4, labels=["Low", "Medium", "High", "Very_High"], duplicates="drop"
    ).astype("string")
    out["quantity_band"] = pd.cut(
        out["quantity"], bins=[0, 1, 3, np.inf], labels=["Single", "Small_Basket", "Large_Basket"]
    ).astype("string")
    # ZIP is a geographic identifier, not a continuous measure.
    out["zip"] = out["zip"].astype("string").str.replace(r"\.0$", "", regex=True).str.zfill(5)
    return out


def customer_features(order_df: pd.DataFrame) -> pd.DataFrame:
    """Build customer-level RFM-style features for clustering/segmentation."""
    reference_date = order_df["order_date"].max() + pd.Timedelta(days=1)
    grouped = order_df.groupby("customer_id", as_index=False).agg(
        recency_days=("order_date", lambda x: int((reference_date - x.max()).days)),
        frequency_orders=("order_id", "nunique"),
        monetary_sales=("sales", "sum"),
        average_order_value=("sales", "mean"),
        total_quantity=("quantity", "sum"),
        average_shipping_days=("shipping_days", "mean"),
        categories_bought=("category", "nunique"),
        channels_used=("channel", "nunique"),
        devices_used=("device_type", "nunique"),
    )
    grouped["return_rate"] = (
        order_df.assign(is_returned=(order_df["delivery_status"].eq("Returned")).astype(int))
        .groupby("customer_id")["is_returned"]
        .mean()
        .to_numpy()
    )
    grouped["delivery_success_rate"] = (
        order_df.assign(is_delivered=(order_df["delivery_status"].eq("Delivered")).astype(int))
        .groupby("customer_id")["is_delivered"]
        .mean()
        .to_numpy()
    )
    grouped["customer_lifetime_days"] = (
        order_df.groupby("customer_id")["order_date"].max().to_numpy()
        - order_df.groupby("customer_id")["order_date"].min().to_numpy()
    ) / np.timedelta64(1, "D")
    grouped["customer_lifetime_days"] = grouped["customer_lifetime_days"].astype(float)
    return grouped


def summarize_numeric(df: pd.DataFrame) -> pd.DataFrame:
    numeric = [c for c in ["price", "quantity", "sales", "shipping_days"] if c in df.columns]
    summary = df[numeric].describe(percentiles=[0.01, 0.25, 0.50, 0.75, 0.99]).T
    summary["missing"] = df[numeric].isna().sum()
    summary["skewness"] = df[numeric].skew(numeric_only=True)
    summary["kurtosis"] = df[numeric].kurtosis(numeric_only=True)
    return summary.reset_index(names="feature")


def iqr_outliers(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    rows = []
    for column in columns:
        series = pd.to_numeric(df[column], errors="coerce").dropna()
        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (series < lower) | (series > upper)
        rows.append(
            {
                "feature": column,
                "q1": q1,
                "q3": q3,
                "lower_bound": lower,
                "upper_bound": upper,
                "outlier_count": int(mask.sum()),
                "outlier_percent": float(mask.mean() * 100),
            }
        )
    return pd.DataFrame(rows)


def categorical_summary(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    parts = []
    for column in columns:
        counts = (
            df[column].value_counts(dropna=False).rename_axis("value").reset_index(name="count")
        )
        counts.insert(0, "feature", column)
        counts["percent"] = counts["count"] / len(df) * 100
        parts.append(counts)
    return pd.concat(parts, ignore_index=True)


def statistical_tests(order_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return numeric relationship tests and categorical association tests.

    Non-parametric tests are used where appropriate because sales and shipping
    durations are not assumed to be normally distributed.
    """
    numeric_rows = []
    for left, right in [("price", "sales"), ("quantity", "sales"), ("shipping_days", "sales")]:
        x, y = order_df[left].astype(float), order_df[right].astype(float)
        rho, p_value = stats.spearmanr(x, y, nan_policy="omit")
        numeric_rows.append(
            {
                "test": "Spearman rank correlation",
                "variable_1": left,
                "variable_2": right,
                "statistic": float(rho),
                "p_value": float(p_value),
                "significant_at_0_05": bool(p_value < 0.05),
            }
        )

    # Kruskal-Wallis tests compare sales across independent categories.
    for column in ["category", "customer_segment", "channel", "device_type"]:
        groups = [g["sales"].to_numpy() for _, g in order_df.groupby(column, observed=True)]
        statistic, p_value = stats.kruskal(*groups)
        numeric_rows.append(
            {
                "test": "Kruskal-Wallis",
                "variable_1": "sales",
                "variable_2": column,
                "statistic": float(statistic),
                "p_value": float(p_value),
                "significant_at_0_05": bool(p_value < 0.05),
            }
        )

    categorical_rows = []
    for left, right in [
        ("customer_segment", "delivery_status"),
        ("category", "delivery_status"),
        ("channel", "delivery_status"),
        ("device_type", "delivery_status"),
        ("payment_method", "delivery_status"),
    ]:
        table = pd.crosstab(order_df[left], order_df[right])
        chi2, p_value, dof, expected = stats.chi2_contingency(table)
        n = table.to_numpy().sum()
        min_dimension = min(table.shape) - 1
        cramers_v = np.sqrt((chi2 / n) / min_dimension) if min_dimension > 0 else np.nan
        categorical_rows.append(
            {
                "test": "Chi-square independence",
                "variable_1": left,
                "variable_2": right,
                "chi2": float(chi2),
                "degrees_of_freedom": int(dof),
                "p_value": float(p_value),
                "cramers_v": float(cramers_v),
                "significant_at_0_05": bool(p_value < 0.05),
            }
        )
    return pd.DataFrame(numeric_rows), pd.DataFrame(categorical_rows)


def build_aggregations(order_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    monthly = (
        order_df.assign(order_month_date=order_df["order_date"].dt.to_period("M").dt.to_timestamp())
        .groupby("order_month_date", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            total_sales=("sales", "sum"),
            average_order_value=("sales", "mean"),
            average_quantity=("quantity", "mean"),
            average_shipping_days=("shipping_days", "mean"),
        )
    )
    category = (
        order_df.groupby("category", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            total_sales=("sales", "sum"),
            average_order_value=("sales", "mean"),
            quantity_sold=("quantity", "sum"),
        )
        .sort_values("total_sales", ascending=False)
    )
    channel = (
        order_df.groupby("channel", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            total_sales=("sales", "sum"),
            average_order_value=("sales", "mean"),
            delivered_rate=("delivery_status", lambda s: (s == "Delivered").mean()),
        )
        .sort_values("total_sales", ascending=False)
    )
    state = (
        order_df.groupby("state", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            total_sales=("sales", "sum"),
            average_shipping_days=("shipping_days", "mean"),
            returned_rate=("delivery_status", lambda s: (s == "Returned").mean()),
        )
        .sort_values("total_sales", ascending=False)
    )
    return {"monthly": monthly, "category": category, "channel": channel, "state": state}


def save_figures(
    order_df: pd.DataFrame, aggregations: dict[str, pd.DataFrame], output_dir: Path
) -> None:
    sns.set_theme(style="whitegrid", context="notebook")

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    sns.histplot(order_df["sales"], kde=True, ax=axes[0, 0], color="#2563eb")
    axes[0, 0].set_title("Sales Distribution")
    sns.boxplot(data=order_df, x="category", y="sales", ax=axes[0, 1], color="#93c5fd")
    axes[0, 1].tick_params(axis="x", rotation=35)
    axes[0, 1].set_title("Sales by Category")
    sns.scatterplot(
        data=order_df.sample(min(3000, len(order_df)), random_state=42),
        x="price",
        y="sales",
        hue="quantity",
        alpha=0.65,
        ax=axes[1, 0],
    )
    axes[1, 0].set_title("Price, Quantity, and Sales")
    sns.countplot(
        data=order_df,
        x="delivery_status",
        order=order_df["delivery_status"].value_counts().index,
        ax=axes[1, 1],
        color="#10b981",
    )
    axes[1, 1].set_title("Delivery Status Counts")
    axes[1, 1].tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(output_dir / "eda_overview.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    monthly = aggregations["monthly"]
    fig, ax1 = plt.subplots(figsize=(13, 5))
    sns.lineplot(
        data=monthly, x="order_month_date", y="total_sales", marker="o", ax=ax1, color="#1d4ed8"
    )
    ax1.set_title("Monthly Sales Trend")
    ax1.set_xlabel("Month")
    ax1.set_ylabel("Total Sales")
    fig.tight_layout()
    fig.savefig(output_dir / "monthly_sales_trend.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    pivot = pd.pivot_table(
        order_df,
        index="category",
        columns="customer_segment",
        values="sales",
        aggfunc="sum",
        fill_value=0,
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.heatmap(pivot, annot=True, fmt=",.0f", cmap="Blues", ax=ax)
    ax.set_title("Sales Heatmap: Category × Customer Segment")
    fig.tight_layout()
    fig.savefig(output_dir / "category_segment_heatmap.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_outputs(order_df: pd.DataFrame, customer_df: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    order_df.to_csv(output_dir / "order_features.csv", index=False)
    customer_df.to_csv(output_dir / "customer_features_rfm.csv", index=False)

    checks = quality_checks(order_df)
    checks.to_csv(output_dir / "quality_checks.csv", index=False)
    summarize_numeric(order_df).to_csv(output_dir / "numeric_summary.csv", index=False)
    categorical_summary(order_df, CATEGORICAL_COLUMNS).to_csv(
        output_dir / "categorical_summary.csv", index=False
    )
    iqr_outliers(order_df, ["price", "quantity", "sales", "shipping_days"]).to_csv(
        output_dir / "outlier_summary.csv", index=False
    )
    correlation = order_df[["price", "quantity", "sales", "shipping_days"]].corr(method="spearman")
    correlation.to_csv(output_dir / "spearman_correlation.csv")

    numeric_tests, categorical_tests = statistical_tests(order_df)
    numeric_tests.to_csv(output_dir / "statistical_numeric_tests.csv", index=False)
    categorical_tests.to_csv(output_dir / "statistical_categorical_tests.csv", index=False)

    aggregations = build_aggregations(order_df)
    for name, table in aggregations.items():
        table.to_csv(output_dir / f"aggregation_{name}.csv", index=False)

    with pd.ExcelWriter(output_dir / "python_analysis_tables.xlsx", engine="openpyxl") as writer:
        checks.to_excel(writer, sheet_name="quality_checks", index=False)
        summarize_numeric(order_df).to_excel(writer, sheet_name="numeric_summary", index=False)
        categorical_summary(order_df, CATEGORICAL_COLUMNS).to_excel(
            writer, sheet_name="categorical_summary", index=False
        )
        iqr_outliers(order_df, ["price", "quantity", "sales", "shipping_days"]).to_excel(
            writer, sheet_name="outliers", index=False
        )
        numeric_tests.to_excel(writer, sheet_name="numeric_tests", index=False)
        categorical_tests.to_excel(writer, sheet_name="categorical_tests", index=False)
        for name, table in aggregations.items():
            table.to_excel(writer, sheet_name=name[:31], index=False)

    save_figures(order_df, aggregations, output_dir)

    summary = {
        "rows": int(len(order_df)),
        "customers": int(order_df["customer_id"].nunique()),
        "products": int(order_df["product_id"].nunique()),
        "date_from": str(order_df["order_date"].min().date()),
        "date_to": str(order_df["order_date"].max().date()),
        "total_sales": round(float(order_df["sales"].sum()), 2),
        "average_order_value": round(float(order_df["sales"].mean()), 2),
        "average_shipping_days": round(float(order_df["shipping_days"].mean()), 2),
        "quality_checks_passed": bool(quality_checks(order_df)["passed"].all()),
    }
    (output_dir / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


def main() -> None:
    configure_logging()
    args = parse_args()
    if args.source == "sqlserver":
        raw = load_from_sql_server(
            server=args.server,
            database=args.database,
            driver=args.driver,
            sql_user=args.sql_user,
            sql_password=args.sql_password,
        )
    else:
        logging.info("Loading Excel test source %s", args.input.resolve())
        raw = load_and_validate(args.input)
    logging.info("Loaded %d rows and %d columns", len(raw), len(raw.columns))
    order_features = engineer_order_features(raw)
    customer_rfm = customer_features(order_features)
    write_outputs(order_features, customer_rfm, args.output)
    logging.info("Completed. Outputs saved to %s", args.output.resolve())


if __name__ == "__main__":
    main()
