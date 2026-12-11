
from pathlib import Path

import pandas as pd

# تحديد مسار المشروع
BASE_DIR = Path(r"C:\Users\HP\Desktop\project\BIDM_Project")

# قراءة ملف البيانات
INPUT_FILE = BASE_DIR / "Data" / "Transformed" / "orders_transformed.xlsx"
df = pd.read_excel(INPUT_FILE)

print("FINAL DATA QUALITY CHECKS")
print("=" * 50)

# التأكد من وجود الأعمدة المطلوبة
required_columns = [
    "order_id",
    "price",
    "quantity",
    "sales",
    "order_date",
    "shipping_date",
    "delivery_status",
    "payment_method"
]

missing_columns = [col for col in required_columns if col not in df.columns]

if missing_columns:
    print("Missing columns:", missing_columns)
    raise ValueError("Required columns are missing!")

checks = []

def add_check(name, passed, details):
    checks.append({
        "Check": name,
        "Result": "PASS" if passed else "REVIEW",
        "Details": details
    })

# 1. Missing Values
missing_values = int(df[required_columns].isnull().sum().sum())

add_check(
    "Missing Values",
    missing_values == 0,
    f"{missing_values} missing values"
)

# 2. Duplicate Order IDs
duplicate_ids = int(df["order_id"].duplicated().sum())

add_check(
    "Duplicate Order IDs",
    duplicate_ids == 0,
    f"{duplicate_ids} duplicate IDs"
)

# 3. Numeric Checks
for col in ["price", "quantity", "sales"]:

    numeric_values = pd.to_numeric(df[col], errors="coerce")

    invalid_values = int(numeric_values.isna().sum())
    negative_values = int((numeric_values < 0).sum())

    add_check(
        f"{col} Numeric Check",
        invalid_values == 0 and negative_values == 0,
        f"Invalid: {invalid_values}, Negative: {negative_values}"
    )

# 4. Date Checks
order_dates = pd.to_datetime(df["order_date"], errors="coerce")
shipping_dates = pd.to_datetime(df["shipping_date"], errors="coerce")

invalid_dates = int(
    (order_dates.isna() | shipping_dates.isna()).sum()
)

wrong_date_order = int(
    (shipping_dates < order_dates).sum()
)

add_check(
    "Date Validity",
    invalid_dates == 0,
    f"Invalid date records: {invalid_dates}"
)

add_check(
    "Shipping Date Check",
    wrong_date_order == 0,
    f"Shipping before order: {wrong_date_order}"
)

# 5. Sales Calculation Check
price = pd.to_numeric(df["price"], errors="coerce")
quantity = pd.to_numeric(df["quantity"], errors="coerce")
sales = pd.to_numeric(df["sales"], errors="coerce")

expected_sales = price * quantity

sales_mismatch = int(
    ((sales - expected_sales).abs() > 0.01).sum()
)

add_check(
    "Sales Calculation",
    sales_mismatch == 0,
    f"Records where sales differs from price x quantity: {sales_mismatch}"
)

# 6. Display available categories
print("\nDelivery Status Values:")
print(df["delivery_status"].value_counts(dropna=False))

print("\nPayment Method Values:")
print(df["payment_method"].value_counts(dropna=False))

# 7. Display final results
results = pd.DataFrame(checks)

print("\nFINAL RESULTS")
print("=" * 50)

print(results.to_string(index=False))

print("\nTotal Checks:", len(results))
print("Passed:", (results["Result"] == "PASS").sum())
print("Need Review:", (results["Result"] == "REVIEW").sum())

print("\nQuality Check Completed.")
