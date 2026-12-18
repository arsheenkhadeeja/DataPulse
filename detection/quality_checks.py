
import duckdb
import json

from pathlib import Path
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parents[1]

DATABASE_FILE = PROJECT_DIR / "data" / "datapulse.duckdb"
REPORT_FILE = PROJECT_DIR / "reports" / "quality_report.json"

EXPECTED_COLUMNS = {
    "transaction_id",
    "customer_id",
    "product_category",
    "transaction_amount",
    "transaction_date",
    "payment_method",
    "quantity"
}


def run_quality_checks():

    print("\n========== DATAPULSE QUALITY ENGINE ==========\n")

    if not DATABASE_FILE.exists():
        raise FileNotFoundError(
            "DuckDB database not found. Run the ETL pipeline first."
        )

    con = duckdb.connect(str(DATABASE_FILE), read_only=True)

    try:
        # Read standardized data
        df = con.execute("""
            SELECT * FROM standardized_transactions
        """).df()

        total_records = len(df)

        # 1. Missing values
        missing_values = {
            col: int(df[col].isna().sum())
            for col in df.columns
        }

        # 2. Duplicate transaction IDs
        duplicate_ids = int(
            df["transaction_id"].duplicated().sum()
        )

        # 3. Schema drift
        raw_columns = set(
            row[0] for row in con.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = 'raw_transactions'
            """).fetchall()
        )

        schema_drift = {
            "missing_expected_columns": sorted(
                EXPECTED_COLUMNS - raw_columns
            ),
            "unexpected_columns": sorted(
                raw_columns - EXPECTED_COLUMNS
            )
        }

        # 4. Invalid values
        invalid_amounts = int(
            (df["transaction_amount"] <= 0).sum()
        )

        invalid_quantities = int(
            (df["quantity"] <= 0).sum()
        )

        invalid_dates = int(
            df["transaction_date"].isna().sum()
        )

        # 5. Outlier detection using IQR
        amount = df["transaction_amount"].dropna()

        q1 = amount.quantile(0.25)
        q3 = amount.quantile(0.75)

        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outliers = int(
            (
                (df["transaction_amount"] < lower_bound) |
                (df["transaction_amount"] > upper_bound)
            ).sum()
        )

        # 6. Completeness
        missing_total = sum(missing_values.values())

        total_cells = total_records * len(df.columns)

        completeness = (
            100 * (1 - missing_total / total_cells)
            if total_cells else 0
        )

        # Create quality report
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_records": total_records,
            "missing_values": missing_values,
            "duplicate_transaction_ids": duplicate_ids,
            "schema_drift": schema_drift,
            "invalid_amounts": invalid_amounts,
            "invalid_quantities": invalid_quantities,
            "invalid_dates": invalid_dates,
            "outlier_count": outliers,
            "completeness_percentage": round(
                completeness, 2
            )
        }

        # Save report
        REPORT_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(REPORT_FILE, "w") as file:
            json.dump(report, file, indent=4)

        # Display results
        print(f"Total records: {total_records}")

        print("\n1. MISSING VALUES")
        for col, count in missing_values.items():
            print(f"{col}: {count}")

        print("\n2. DUPLICATE TRANSACTIONS")
        print(duplicate_ids)

        print("\n3. SCHEMA DRIFT")
        print(schema_drift)

        print("\n4. INVALID VALUES")
        print(f"Invalid amounts: {invalid_amounts}")
        print(f"Invalid quantities: {invalid_quantities}")
        print(f"Invalid dates: {invalid_dates}")

        print("\n5. STATISTICAL OUTLIERS")
        print(outliers)

        print("\n6. DATA COMPLETENESS")
        print(f"{completeness:.2f}%")

        print("\nQuality report saved to:")
        print(REPORT_FILE)

        print("\nDataPulse Quality Engine completed!")

    finally:
        con.close()


if __name__ == "__main__":
    run_quality_checks()
