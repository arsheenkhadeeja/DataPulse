
import pandas as pd
import numpy as np
from pathlib import Path

# Reproducible synthetic dataset
np.random.seed(42)

BASE_DIR = Path(__file__).resolve().parent
BASE_DIR.mkdir(exist_ok=True)

N = 10_000

categories = [
    "Electronics",
    "Clothing",
    "Groceries",
    "Furniture",
    "Books"
]

payments = [
    "UPI",
    "Credit Card",
    "Debit Card",
    "Cash",
    "Net Banking"
]

# Generate clean transaction data
clean_data = pd.DataFrame({
    "transaction_id": [
        f"TXN{i:05d}" for i in range(1, N + 1)
    ],
    "customer_id": [
        f"CUST{np.random.randint(1, 2001):05d}"
        for _ in range(N)
    ],
    "product_category": np.random.choice(
        categories, N
    ),
    "transaction_amount": np.round(
        np.random.lognormal(7, 0.7, N), 2
    ),
    "transaction_date": pd.date_range(
        start="2026-01-01",
        periods=N,
        freq="h"
    ),
    "payment_method": np.random.choice(
        payments, N
    ),
    "quantity": np.random.randint(1, 6, N)
})

# Save original clean dataset
clean_data.to_csv(
    BASE_DIR / "clean_transactions.csv",
    index=False
)

# Create faulty copy
faulty_data = clean_data.copy()

# 1. Introduce missing customer IDs
missing_indices = np.random.choice(
    faulty_data.index,
    size=500,
    replace=False
)

faulty_data.loc[
    missing_indices, "customer_id"
] = None

# 2. Introduce duplicate transactions
duplicates = faulty_data.sample(
    n=200,
    random_state=42
)

faulty_data = pd.concat(
    [faulty_data, duplicates],
    ignore_index=True
)

# 3. Introduce schema drift
faulty_data.rename(
    columns={
        "transaction_amount": "txn_amount"
    },
    inplace=True
)

# 4. Introduce abnormal transaction amounts
outlier_indices = np.random.choice(
    faulty_data.index,
    size=100,
    replace=False
)

faulty_data.loc[
    outlier_indices, "txn_amount"
] = 1000000

# 5. Introduce distribution drift
drift_indices = np.random.choice(
    faulty_data.index,
    size=1000,
    replace=False
)

faulty_data.loc[
    drift_indices, "product_category"
] = "Electronics"

# Save faulty dataset
faulty_data.to_csv(
    BASE_DIR / "faulty_transactions.csv",
    index=False
)

print("DataPulse dataset generation completed!")

print(f"Clean records: {len(clean_data)}")
print(f"Faulty records: {len(faulty_data)}")
print(f"Missing customer IDs: {faulty_data['customer_id'].isna().sum()}")
print("Duplicate records:", faulty_data.duplicated().sum())
print("Schema drift: transaction_amount renamed to txn_amount")
print("Abnormal transaction amounts introduced: 100")
print("Distribution drift introduced in product_category")

print("\nFiles saved successfully.")

