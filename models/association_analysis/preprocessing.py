
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["customer_id", "order_id", "category"]


def load_transaction_data(file_path: str | Path) -> pd.DataFrame:
    """
    Load and validate the processed order dataset.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Transaction dataset not found: {file_path}"
        )

    df = pd.read_excel(file_path)

    if df.empty:
        raise ValueError("Transaction dataset is empty.")

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df[REQUIRED_COLUMNS].isnull().any().any():
        raise ValueError(
            "Required transaction columns contain missing values."
        )

    return df


def prepare_customer_transactions(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Convert order-level data into a customer-category
    binary transaction matrix.

    Each row represents one customer.
    Each column represents one product category.
    """

    if df.empty:
        raise ValueError("Input dataset is empty.")

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df[REQUIRED_COLUMNS].isnull().any().any():
        raise ValueError(
            "Required transaction columns contain missing values."
        )

    # Each customer-category combination appears once.
    customer_categories = df[
        ["customer_id", "category"]
    ].drop_duplicates()

    # Convert customer-category records into a binary matrix.
    transactions = (
        customer_categories.assign(purchased=1)
        .pivot(
            index="customer_id",
            columns="category",
            values="purchased",
        )
        .fillna(0)
        .astype("int8")
    )

    # Ensure consistent ordering.
    transactions = transactions.sort_index(axis=1)

    return transactions

def segment_customers_by_frequency(
    df: pd.DataFrame,
) -> pd.Series:
    """
    Segment customers according to their total order frequency.
    """
    if df.empty:
        raise ValueError("Input dataset is empty.")

    missing_columns = [
        column
        for column in ["customer_id", "order_id"]
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df[["customer_id", "order_id"]].isnull().any().any():
        raise ValueError(
            "Customer and order IDs cannot contain missing values."
        )

    customer_orders = (
        df.groupby("customer_id")["order_id"]
        .nunique()
    )

    frequency_groups = pd.cut(
        customer_orders,
        bins=[0, 1, 3, 5, 10, float("inf")],
        labels=[
            "One-time",
            "Low-frequency",
            "Moderate-frequency",
            "Frequent",
            "Very frequent",
        ],
    )

    return frequency_groups