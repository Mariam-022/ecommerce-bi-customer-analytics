

from pathlib import Path

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------
# 0. Project paths and display settings
# ---------------------------------------------------------------------
# This script is stored in BIDM_Project/ETL, so its parent is the project root.
PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_FILE = PROJECT_DIR / "Data" / "Source" / "orders_dataset.xlsx"
TRANSFORMED_DIR = PROJECT_DIR / "Data" / "Transformed"
OUTPUT_DIR = PROJECT_DIR / "Output"

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 140)


# ---------------------------------------------------------------------
# 1. Extract - read the source workbook
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("1. EXTRACT")
print("=" * 65)

if not SOURCE_FILE.exists():
    raise FileNotFoundError(
        f"Source file was not found: {SOURCE_FILE}\n"
        "Place orders_dataset.xlsx inside BIDM_Project/Data/Source/"
    )

excel = pd.ExcelFile(SOURCE_FILE)
print("Source file:", SOURCE_FILE)
print("Available sheets:", excel.sheet_names)

if "cleaned_orders" not in excel.sheet_names:
    raise ValueError(
        "The expected sheet 'cleaned_orders' was not found. "
        f"Available sheets: {excel.sheet_names}"
    )

df = pd.read_excel(SOURCE_FILE, sheet_name="cleaned_orders")
print(f"\nExtracted successfully: {df.shape[0]:,} rows x {df.shape[1]} columns")
print("\nFirst five rows:")
print(df.head().to_string(index=False))


# ---------------------------------------------------------------------
# 2. Data profiling - inspect structure and data types
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("2. DATA PROFILING")
print("=" * 65)

print("Column names:")
print(df.columns.tolist())

print("\nData types and non-null counts:")
df.info()

print("\nDescriptive statistics:")
print(df.describe(include="all").T.to_string())


# ---------------------------------------------------------------------
# 3. Data quality assessment
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("3. DATA QUALITY ASSESSMENT")
print("=" * 65)

quality = pd.DataFrame(
    {
        "data_type": df.dtypes.astype(str),
        "missing_values": df.isna().sum(),
        "unique_values": df.nunique(dropna=True),
    }
)
print("Column quality profile:")
print(quality.to_string())

required_columns = {
    "order_id", "customer_id", "product_id", "category", "price",
    "quantity", "sales", "order_date", "shipping_date", "zip",
    "delivery_status",
}
missing_columns = required_columns.difference(df.columns)
if missing_columns:
    raise KeyError(f"Required columns are missing from the dataset: {sorted(missing_columns)}")

checks = {
    "Total rows": len(df),
    "Total columns": len(df.columns),
    "Duplicate full rows": int(df.duplicated().sum()),
    "Duplicate order_id": int(df["order_id"].duplicated().sum()),
    "Missing cells": int(df.isna().sum().sum()),
    "Sales formula mismatches (sales != price * quantity)": int(
        (~np.isclose(df["sales"], df["price"] * df["quantity"])).sum()
    ),
    "Shipping date earlier than order date": int(
        (df["shipping_date"] < df["order_date"]).sum()
    ),
    "Non-positive prices": int((df["price"] <= 0).sum()),
    "Non-positive quantities": int((df["quantity"] <= 0).sum()),
}

print("\nQuality checks:")
print(pd.Series(checks, name="Result").to_frame().to_string())


# ---------------------------------------------------------------------
# 4. Transform - add analytical columns
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("4. TRANSFORM")
print("=" * 65)

# Keep the extracted dataframe unchanged; transform a separate copy.
transformed = df.copy()

# Convert date columns to datetime. Invalid values become NaT and are
# identified by the validation checks below.
transformed["order_date"] = pd.to_datetime(
    transformed["order_date"], errors="coerce"
)
transformed["shipping_date"] = pd.to_datetime(
    transformed["shipping_date"], errors="coerce"
)

# Calculate the number of days between ordering and shipping.
transformed["shipping_days"] = (
    transformed["shipping_date"] - transformed["order_date"]
).dt.days

# Extract date parts for time-based analysis.
transformed["order_year"] = transformed["order_date"].dt.year
transformed["order_month"] = transformed["order_date"].dt.month
transformed["order_quarter"] = transformed["order_date"].dt.quarter
transformed["order_day_name"] = transformed["order_date"].dt.day_name()

# Assumption: Saturday and Sunday are treated as weekend days.
transformed["is_weekend"] = transformed["order_date"].dt.dayofweek >= 5

# ZIP is an identifier, not a numeric measure. Store it as text and pad
# to five characters. This formatting does not verify geographic validity.
transformed["zip"] = (
    transformed["zip"].astype("string").str.zfill(5)
)

print("Transformation complete.")
print("Original columns:", len(df.columns))
print("Transformed columns:", len(transformed.columns))
print("\nPreview of transformed columns:")
preview_columns = [
    "order_id", "order_date", "shipping_date", "shipping_days",
    "order_year", "order_month", "order_quarter", "order_day_name",
    "is_weekend", "zip",
]
print(transformed[preview_columns].head().to_string(index=False))


# ---------------------------------------------------------------------
# 5. Validate the transformed data
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("5. TRANSFORMATION VALIDATION")
print("=" * 65)

validation = {
    "Rows preserved": len(transformed) == len(df),
    "Order IDs preserved and unique": transformed["order_id"].is_unique,
    "No missing order dates": transformed["order_date"].notna().all(),
    "No missing shipping dates": transformed["shipping_date"].notna().all(),
    "No negative shipping duration": (transformed["shipping_days"] >= 0).all(),
    "Sales formula still matches": np.isclose(
        transformed["sales"], transformed["price"] * transformed["quantity"]
    ).all(),
    "ZIP stored as text": str(transformed["zip"].dtype).startswith("string"),
}

validation_results = pd.Series(validation, name="Passed")
print(validation_results.to_frame().to_string())
print("\nAll validation checks passed:", all(validation.values()))


# ---------------------------------------------------------------------
# 6. Load - save transformed data and profiling outputs to Excel
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("6. FILE-BASED LOAD")
print("=" * 65)

TRANSFORMED_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

transformed_file = TRANSFORMED_DIR / "orders_transformed.xlsx"
profile_file = OUTPUT_DIR / "data_quality_profile.xlsx"

transformed.to_excel(transformed_file, index=False)

with pd.ExcelWriter(profile_file, engine="openpyxl") as writer:
    quality.to_excel(writer, sheet_name="column_profile")
    pd.Series(checks, name="result").to_frame().to_excel(
        writer, sheet_name="quality_checks"
    )
    validation_results.to_frame().to_excel(
        writer, sheet_name="transform_validation"
    )

print("Transformed dataset saved to:", transformed_file)
print("Profiling report saved to:", profile_file)


# ---------------------------------------------------------------------
# 7. Key dataset summary
# ---------------------------------------------------------------------
print("\n" + "=" * 65)
print("7. DATASET SUMMARY")
print("=" * 65)

summary = pd.Series(
    {
        "Rows": len(transformed),
        "Columns after transformation": len(transformed.columns),
        "Unique customers": transformed["customer_id"].nunique(),
        "Unique products": transformed["product_id"].nunique(),
        "Product categories": transformed["category"].nunique(),
        "Total sales": round(transformed["sales"].sum(), 2),
        "Average order sales": round(transformed["sales"].mean(), 2),
        "Order date from": transformed["order_date"].min(),
        "Order date to": transformed["order_date"].max(),
        "Average shipping days": round(transformed["shipping_days"].mean(), 2),
    },
    name="Value",
)
print(summary.to_frame().to_string())

print("\nDelivery status counts:")
print(transformed["delivery_status"].value_counts().to_frame("orders").to_string())

print("\nETL profiling script finished.")
