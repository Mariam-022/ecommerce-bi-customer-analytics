
import pandas as pd


def profile_customer_segments(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Generate business profiles for customer segments.

    Each row represents one customer.
    """

    required_columns = [
        "customer_id",
        "cluster",
        "recency_days",
        "frequency_orders",
        "monetary_sales",
        "average_order_value",
        "total_quantity",
        "average_shipping_days",
        "categories_bought",
        "channels_used",
        "devices_used",
        "return_rate",
        "delivery_success_rate",
        "customer_lifetime_days",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df.empty:
        raise ValueError("Customer dataset is empty.")

    if df["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs detected.")

    if df["cluster"].isna().any():
        raise ValueError("Missing cluster assignments detected.")

    # Aggregate customer behavior by cluster.
    profile = (
        df.groupby("cluster")
        .agg(
            customer_count=("customer_id", "nunique"),
            total_revenue=("monetary_sales", "sum"),

            mean_recency=("recency_days", "mean"),
            median_recency=("recency_days", "median"),

            mean_frequency=("frequency_orders", "mean"),
            median_frequency=("frequency_orders", "median"),

            mean_monetary=("monetary_sales", "mean"),
            median_monetary=("monetary_sales", "median"),

            mean_order_value=("average_order_value", "mean"),
            median_order_value=("average_order_value", "median"),

            mean_quantity=("total_quantity", "mean"),
            median_quantity=("total_quantity", "median"),

            mean_shipping_days=("average_shipping_days", "mean"),

            mean_categories=("categories_bought", "mean"),
            mean_channels=("channels_used", "mean"),
            mean_devices=("devices_used", "mean"),

            mean_return_rate=("return_rate", "mean"),
            mean_delivery_success=("delivery_success_rate", "mean"),

            mean_customer_lifetime=("customer_lifetime_days", "mean"),
            median_customer_lifetime=("customer_lifetime_days", "median"),
        )
        .reset_index()
    )

    # Calculate customer and revenue contribution.
    total_customers = profile["customer_count"].sum()
    total_revenue = profile["total_revenue"].sum()

    profile["customer_percentage"] = (
        profile["customer_count"] / total_customers * 100
    )

    profile["revenue_percentage"] = (
        profile["total_revenue"] / total_revenue * 100
    )

    return profile.sort_values("cluster").reset_index(drop=True)
