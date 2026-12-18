
import pandas as pd
import duckdb

from pathlib import Path

# Find the main DataPulse directory
PROJECT_DIR = Path(__file__).resolve().parents[1]

# File locations
INPUT_FILE = PROJECT_DIR / "data" / "faulty_transactions.csv"
DATABASE_FILE = PROJECT_DIR / "data" / "datapulse.duckdb"


def run_etl():

    print("\n========== DATAPULSE ETL PIPELINE ==========\n")

    # STEP 1: EXTRACT
    print("[1/3] Extracting transaction data...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    print(f"Records extracted: {len(df)}")
    print(f"Original columns: {list(df.columns)}")

    # STEP 2: TRANSFORM
    print("\n[2/3] Transforming transaction data...")

    # Preserve the incoming schema in raw_transactions.
    # Normalize the renamed amount column for analytics.
    df = df.rename(
        columns={
            "txn_amount": "transaction_amount"
        }
    )

    required_columns = [
        "transaction_id",
        "customer_id",
        "product_category",
        "transaction_amount",
        "transaction_date",
        "payment_method",
        "quantity"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {missing_columns}"
        )

    df = df[required_columns].copy()

    # Standardize data types
    df["transaction_amount"] = pd.to_numeric(
        df["transaction_amount"],
        errors="coerce"
    )

    df["quantity"] = pd.to_numeric(
        df["quantity"],
        errors="coerce"
    )

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )

    print("Column names standardized.")
    print("Data types converted.")

    # STEP 3: LOAD
    print("\n[3/3] Loading data into DuckDB...")

    connection = duckdb.connect(str(DATABASE_FILE))

    try:
        # Store original incoming data
        connection.register("incoming_raw", pd.read_csv(INPUT_FILE))

        connection.execute("""
            CREATE OR REPLACE TABLE raw_transactions AS
            SELECT * FROM incoming_raw
        """)

        connection.unregister("incoming_raw")

        # Store standardized data
        connection.register("standardized_df", df)

        connection.execute("""
            CREATE OR REPLACE TABLE standardized_transactions AS
            SELECT * FROM standardized_df
        """)

        connection.unregister("standardized_df")

        # Verify loaded records
        raw_count = connection.execute("""
            SELECT COUNT(*) FROM raw_transactions
        """).fetchone()[0]

        standardized_count = connection.execute("""
            SELECT COUNT(*) FROM standardized_transactions
        """).fetchone()[0]

        # Show a sample
        sample = connection.execute("""
            SELECT *
            FROM standardized_transactions
            LIMIT 5
        """).df()

        print("\n========== ETL RESULTS ==========")
        print(f"Raw records: {raw_count}")
        print(f"Standardized records: {standardized_count}")

        print("\nSample standardized records:")
        print(sample.to_string(index=False))

    finally:
        connection.close()

    print("\nDatabase saved at:")
    print(DATABASE_FILE)

    print("\nDataPulse ETL completed successfully!")


if __name__ == "__main__":
    run_etl()
