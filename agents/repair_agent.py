
import pandas as pd
import duckdb
import json

from pathlib import Path
from datetime import datetime


# ==========================================
# DATAPULSE REPAIR AGENT
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

DATABASE_FILE = PROJECT_DIR / "data" / "datapulse.duckdb"
REPORT_DIR = PROJECT_DIR / "reports"
DATA_DIR = PROJECT_DIR / "data"

REPAIRED_FILE = DATA_DIR / "repaired_transactions.csv"
QUARANTINE_FILE = DATA_DIR / "quarantined_transactions.csv"
AUDIT_FILE = REPORT_DIR / "repair_audit.json"


# ==========================================
# LOAD DATA
# ==========================================

def load_data():

    if not DATABASE_FILE.exists():
        raise FileNotFoundError(
            "DuckDB database not found. Run ETL first."
        )

    connection = duckdb.connect(
        str(DATABASE_FILE),
        read_only=True
    )

    try:
        df = connection.execute("""
            SELECT * FROM standardized_transactions
        """).df()

    finally:
        connection.close()

    return df


# ==========================================
# DETECT AND REPAIR ISSUES
# ==========================================

def run_repair():

    print("\n==========================================")
    print("          DATAPULSE REPAIR AGENT")
    print("==========================================")

    df = load_data()

    original_count = len(df)

    print(f"\nRecords received: {original_count}")

    # Keep track of original row positions
    df["_source_row"] = range(1, len(df) + 1)

    # Store reasons for quarantining each record
    reasons = [[] for _ in range(len(df))]

    # 1. Missing customer IDs
    missing_customer = df["customer_id"].isna()

    # 2. Missing transaction IDs
    missing_transaction = df["transaction_id"].isna()

    # 3. Duplicate transaction IDs
    duplicates = (
        df["transaction_id"].notna()
        & df["transaction_id"].duplicated(keep="first")
    )

    # 4. Invalid transaction amounts
    df["transaction_amount"] = pd.to_numeric(
        df["transaction_amount"],
        errors="coerce"
    )

    invalid_amount = (
        df["transaction_amount"].isna()
        | (df["transaction_amount"] <= 0)
    )

    # 5. Invalid quantities
    df["quantity"] = pd.to_numeric(
        df["quantity"],
        errors="coerce"
    )

    invalid_quantity = (
        df["quantity"].isna()
        | (df["quantity"] <= 0)
    )

    # 6. Invalid dates
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )

    invalid_date = df["transaction_date"].isna()

    # Assign quarantine reasons
    checks = [
        (missing_customer, "Missing customer ID"),
        (missing_transaction, "Missing transaction ID"),
        (duplicates, "Duplicate transaction ID"),
        (invalid_amount, "Invalid transaction amount"),
        (invalid_quantity, "Invalid quantity"),
        (invalid_date, "Invalid transaction date")
    ]

    for mask, reason in checks:

        for position in range(len(df)):
            if bool(mask.iloc[position]):
                reasons[position].append(reason)

    # 7. Statistical outlier detection
    # Outliers are flagged, not automatically removed.

    valid_amounts = df["transaction_amount"].dropna()

    if len(valid_amounts) > 0:

        q1 = valid_amounts.quantile(0.25)
        q3 = valid_amounts.quantile(0.75)

        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outlier_mask = (
            (df["transaction_amount"] < lower_bound)
            | (df["transaction_amount"] > upper_bound)
        ).fillna(False)

    else:
        lower_bound = None
        upper_bound = None
        outlier_mask = pd.Series(False, index=df.index)

    # ==========================================
    # SEPARATE CLEAN AND QUARANTINED RECORDS
    # ==========================================

    quarantine_mask = pd.Series(
        [len(reason) > 0 for reason in reasons],
        index=df.index
    )

    clean_df = df.loc[~quarantine_mask].copy()
    quarantine_df = df.loc[quarantine_mask].copy()

    # Add review flags to clean records
    clean_df["review_required"] = (
        outlier_mask.loc[~quarantine_mask].values
    )

    clean_df["review_reason"] = [
        "Statistical outlier - manual review recommended"
        if flag else ""
        for flag in clean_df["review_required"]
    ]

    # Add quarantine reasons
    quarantine_df["quarantine_reason"] = [
        "; ".join(reasons[position])
        for position in range(len(df))
        if reasons[position]
    ]

    # Remove internal tracking column
    clean_df.drop(columns=["_source_row"], inplace=True)
    quarantine_df.drop(columns=["_source_row"], inplace=True)

    # ==========================================
    # SAVE OUTPUTS
    # ==========================================

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    clean_df.to_csv(REPAIRED_FILE, index=False)
    quarantine_df.to_csv(QUARANTINE_FILE, index=False)

    # ==========================================
    # AUDIT REPORT
    # ==========================================

    audit = {

        "project": "DataPulse",

        "generated_at": datetime.now().isoformat(),

        "original_records": original_count,

        "repaired_records": len(clean_df),

        "quarantined_records": len(quarantine_df),

        "outliers_flagged_for_review": int(
            (outlier_mask & ~quarantine_mask).sum()
        ),

        "quarantine_reasons": {
            reason: int(mask.sum())
            for mask, reason in checks
        },

        "iqr_lower_bound": (
            float(lower_bound)
            if lower_bound is not None else None
        ),

        "iqr_upper_bound": (
            float(upper_bound)
            if upper_bound is not None else None
        ),

        "original_dataset_preserved": True,

        "repaired_file": str(REPAIRED_FILE),

        "quarantine_file": str(QUARANTINE_FILE)
    }

    with open(AUDIT_FILE, "w", encoding="utf-8") as file:
        json.dump(audit, file, indent=4)

    # ==========================================
    # DISPLAY RESULTS
    # ==========================================

    print("\n========== REPAIR RESULTS ==========")

    print("Original records:", original_count)

    print("Repaired records:", len(clean_df))

    print("Quarantined records:", len(quarantine_df))

    print(
        "Outliers flagged for review:",
        audit["outliers_flagged_for_review"]
    )

    print("\n========== QUARANTINE BREAKDOWN ==========")

    for reason, count in audit["quarantine_reasons"].items():
        print(f"{reason}: {count}")

    print("\n========== GENERATED FILES ==========")

    print("Repaired dataset:", REPAIRED_FILE)

    print("Quarantined dataset:", QUARANTINE_FILE)

    print("Audit report:", AUDIT_FILE)

    print("\nDataPulse Repair Agent completed!")


if __name__ == "__main__":
    try:
        run_repair()

    except Exception as error:
        print("\nREPAIR AGENT ERROR")
        print(type(error).__name__)
        print(str(error))
