
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler


# Features used by the K-Means model.
# customer_id is intentionally excluded.
CLUSTER_FEATURES = [
    "recency_days",
    "frequency_orders",
    "monetary_sales",
]

# Features that require logarithmic transformation.
LOG_FEATURES = [
    "frequency_orders",
    "monetary_sales",
]


def load_customer_data(file_path: str | Path) -> pd.DataFrame:
    """
    Load the customer-level RFM dataset.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Customer dataset not found: {file_path}"
        )

    df = pd.read_csv(file_path)

    return validate_customer_data(df)


def validate_customer_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate the structure and values of the customer dataset.
    """

    if df.empty:
        raise ValueError("Customer dataset is empty.")

    required_columns = ["customer_id"] + CLUSTER_FEATURES

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df["customer_id"].isna().any():
        raise ValueError("Customer IDs contain missing values.")

    if df["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs detected.")

    numeric_features = df[CLUSTER_FEATURES]

    if numeric_features.isna().any().any():
        raise ValueError("RFM features contain missing values.")

    if not np.isfinite(numeric_features.to_numpy()).all():
        raise ValueError("RFM features contain infinite values.")

    if (numeric_features < 0).any().any():
        raise ValueError("RFM features contain negative values.")

    if (numeric_features["frequency_orders"] < 1).any():
        raise ValueError(
            "Frequency must be at least one order per customer."
        )

    return df.copy()


def prepare_features(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, RobustScaler]:
    """
    Apply log transformations and RobustScaler.

    Returns:
        X_scaled: Scaled model features.
        scaler: Fitted RobustScaler instance.
    """

    X = df[CLUSTER_FEATURES].copy()

    # Apply log1p to highly skewed features.
    for column in LOG_FEATURES:
        X[column] = np.log1p(X[column])

    # Fit and apply RobustScaler.
    scaler = RobustScaler()

    X_scaled_array = scaler.fit_transform(X)

    X_scaled = pd.DataFrame(
        X_scaled_array,
        columns=CLUSTER_FEATURES,
        index=df.index,
    )

    return X_scaled, scaler
