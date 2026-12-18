
import pandas as pd
import json

from pathlib import Path
from datetime import datetime


# ==========================================
# DATAPULSE VALIDATION AGENT
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_DIR / "data"
REPORT_DIR = PROJECT_DIR / "reports"

REPAIRED_FILE = DATA_DIR / "repaired_transactions.csv"
QUARANTINE_FILE = DATA_DIR / "quarantined_transactions.csv"
AUDIT_FILE = REPORT_DIR / "repair_audit.json"

OUTPUT_FILE = REPORT_DIR / "validation_report.json"


def run_validation():

    print("\n==========================================")
    print("        DATAPULSE VALIDATION AGENT")
    print("==========================================")

    # Check required files
    for file in [REPAIRED_FILE, QUARANTINE_FILE, AUDIT_FILE]:
        if not file.exists():
            raise FileNotFoundError(
                f"Required file not found: {file}"
            )

    # Load repaired and quarantined datasets
    clean = pd.read_csv(REPAIRED_FILE)
    quarantine = pd.read_csv(QUARANTINE_FILE)

    with open(AUDIT_FILE, "r", encoding="utf-8") as file:
        audit = json.load(file)

    checks = []

    def add_check(name, passed, details):
        checks.append({
            "check": name,
            "status": "PASS" if passed else "FAIL",
            "details": details
        })

    # 1. Required columns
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
        if col not in clean.columns
    ]

    add_check(
        "Required schema",
        len(missing_columns) == 0,
        {
            "missing_columns": missing_columns
        }
    )

    # Continue data checks only if schema is valid
    if not missing_columns:

        # 2. Missing customer IDs
        missing_customers = int(
            clean["customer_id"].isna().sum()
        )

        add_check(
            "Missing customer IDs",
            missing_customers == 0,
            {"remaining_missing": missing_customers}
        )

        # 3. Duplicate transaction IDs
        duplicate_ids = int(
            clean["transaction_id"].duplicated().sum()
        )

        add_check(
            "Duplicate transaction IDs",
            duplicate_ids == 0,
            {"remaining_duplicates": duplicate_ids}
        )

        # 4. Invalid transaction amounts
        amounts = pd.to_numeric(
            clean["transaction_amount"],
            errors="coerce"
        )

        invalid_amounts = int(
            (amounts.isna() | (amounts <= 0)).sum()
        )

        add_check(
            "Valid transaction amounts",
            invalid_amounts == 0,
            {"invalid_amounts": invalid_amounts}
        )

        # 5. Invalid quantities
        quantities = pd.to_numeric(
            clean["quantity"],
            errors="coerce"
        )

        invalid_quantities = int(
            (quantities.isna() | (quantities <= 0)).sum()
        )

        add_check(
            "Valid quantities",
            invalid_quantities == 0,
            {"invalid_quantities": invalid_quantities}
        )

        # 6. Invalid dates
        dates = pd.to_datetime(
            clean["transaction_date"],
            errors="coerce"
        )

        invalid_dates = int(dates.isna().sum())

        add_check(
            "Valid transaction dates",
            invalid_dates == 0,
            {"invalid_dates": invalid_dates}
        )

    # 7. Record conservation
    original_count = audit.get("original_records", 0)

    repaired_count = len(clean)
    quarantined_count = len(quarantine)

    conserved = (
        repaired_count + quarantined_count == original_count
    )

    add_check(
        "Record conservation",
        conserved,
        {
            "original": original_count,
            "repaired": repaired_count,
            "quarantined": quarantined_count,
            "total_after_repair": (
                repaired_count + quarantined_count
            )
        }
    )

    # 8. Outlier review tracking
    review_count = (
        int(clean["review_required"].fillna(False).astype(str)
            .str.lower().isin(["true", "1"]).sum())
        if "review_required" in clean.columns
        else 0
    )

    add_check(
        "Outlier review tracking",
        "review_required" in clean.columns,
        {
            "outliers_flagged_for_review": review_count,
            "note": "Flagged outliers are not automatically deleted."
        }
    )

    # ==========================================
    # FINAL VALIDATION STATUS
    # ==========================================

    failed_checks = [
        check for check in checks
        if check["status"] == "FAIL"
    ]

    passed_checks = len(checks) - len(failed_checks)

    final_status = (
        "PASSED" if len(failed_checks) == 0
        else "FAILED - INVESTIGATION REQUIRED"
    )

    report = {
        "project": "DataPulse",
        "generated_at": datetime.now().isoformat(),
        "validation_status": final_status,
        "original_records": original_count,
        "repaired_records": repaired_count,
        "quarantined_records": quarantined_count,
        "checks_passed": passed_checks,
        "checks_failed": len(failed_checks),
        "total_checks": len(checks),
        "results": checks
    }

    # Save validation report
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    # ==========================================
    # DISPLAY RESULTS
    # ==========================================

    print("\n========== VALIDATION RESULTS ==========")

    print("Original records:", original_count)
    print("Repaired records:", repaired_count)
    print("Quarantined records:", quarantined_count)

    print("\nIndividual checks:")

    for check in checks:

        symbol = (
            "[PASS]" if check["status"] == "PASS"
            else "[FAIL]"
        )

        print(f"\n{symbol} {check['check']}")
        print("Details:", check["details"])

    print("\n========== FINAL RESULT ==========")

    print("Validation status:", final_status)
    print("Checks passed:", passed_checks)
    print("Checks failed:", len(failed_checks))

    print("\nReport saved to:")
    print(OUTPUT_FILE)

    print("\nDataPulse Validation Agent completed!")

    return report


if __name__ == "__main__":

    try:
        run_validation()

    except Exception as error:
        print("\nVALIDATION AGENT ERROR")
        print(type(error).__name__)
        print(str(error))
