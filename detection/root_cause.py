
import json

from pathlib import Path
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_DIR / "reports"

QUALITY_FILE = REPORT_DIR / "quality_report.json"
ANOMALY_FILE = REPORT_DIR / "anomaly_report.json"
OUTPUT_FILE = REPORT_DIR / "root_cause_report.json"


def load_report(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required report not found: {file_path}"
        )

    with open(file_path, "r") as file:
        return json.load(file)


def analyze_root_cause(quality, anomaly):

    incidents = []

    # 1. Missing value investigation
    missing = quality.get("missing_values", {})
    missing_customers = missing.get("customer_id", 0)

    if missing_customers > 0:
        incidents.append({
            "issue": "Missing customer IDs",
            "severity": "High",
            "evidence": f"{missing_customers} customer IDs are missing.",
            "likely_cause": (
                "Incomplete or inconsistent incoming customer data."
            ),
            "recommended_action": (
                "Inspect the source records and customer ID mapping."
            )
        })

    # 2. Duplicate investigation
    duplicates = quality.get(
        "duplicate_transaction_ids", 0
    )

    if duplicates > 0:
        incidents.append({
            "issue": "Duplicate transactions",
            "severity": "High",
            "evidence": f"{duplicates} duplicate transaction IDs detected.",
            "likely_cause": (
                "Repeated ingestion, duplicate source records, "
                "or missing deduplication."
            ),
            "recommended_action": (
                "Inspect ingestion history and verify transaction IDs."
            )
        })

    # 3. Schema drift investigation
    schema = quality.get("schema_drift", {})

    missing_columns = schema.get(
        "missing_expected_columns", []
    )

    unexpected_columns = schema.get(
        "unexpected_columns", []
    )

    if missing_columns or unexpected_columns:
        incidents.append({
            "issue": "Schema drift",
            "severity": "High",
            "evidence": {
                "missing_columns": missing_columns,
                "unexpected_columns": unexpected_columns
            },
            "likely_cause": (
                "The incoming source schema differs from the expected schema."
            ),
            "recommended_action": (
                "Compare the source schema with the expected schema "
                "before approving a transformation."
            )
        })

    # 4. Invalid values investigation
    invalid_amounts = quality.get("invalid_amounts", 0)
    invalid_quantities = quality.get("invalid_quantities", 0)
    invalid_dates = quality.get("invalid_dates", 0)

    if invalid_amounts or invalid_quantities or invalid_dates:
        incidents.append({
            "issue": "Invalid data values",
            "severity": "High",
            "evidence": {
                "invalid_amounts": invalid_amounts,
                "invalid_quantities": invalid_quantities,
                "invalid_dates": invalid_dates
            },
            "likely_cause": (
                "Incorrect source values or transformation errors."
            ),
            "recommended_action": (
                "Inspect invalid records and validate source data types."
            )
        })

    # 5. Outlier investigation
    outliers = quality.get("outlier_count", 0)

    if outliers > 0:
        incidents.append({
            "issue": "Statistical outliers",
            "severity": "Medium",
            "evidence": f"{outliers} transaction amounts outside IQR bounds.",
            "likely_cause": (
                "Unusual transactions or changes in transaction patterns."
            ),
            "recommended_action": (
                "Investigate extreme transactions before deciding whether "
                "they are errors or legitimate purchases."
            )
        })

    # 6. Distribution drift investigation
    category_psi = anomaly.get("product_category_psi")

    if category_psi is not None and category_psi >= 0.1:
        incidents.append({
            "issue": "Product category distribution drift",
            "severity": (
                "High" if category_psi >= 0.25 else "Medium"
            ),
            "evidence": {
                "product_category_psi": round(category_psi, 4)
            },
            "likely_cause": (
                "A change in incoming product category distribution."
            ),
            "recommended_action": (
                "Investigate changes in source data, product mix "
                "and ingestion patterns."
            )
        })

    # 7. Transaction amount distribution drift
    amount_psi = anomaly.get("transaction_amount_psi")

    if amount_psi is not None and amount_psi >= 0.1:
        incidents.append({
            "issue": "Transaction amount distribution drift",
            "severity": (
                "High" if amount_psi >= 0.25 else "Medium"
            ),
            "evidence": {
                "transaction_amount_psi": round(amount_psi, 4)
            },
            "likely_cause": (
                "A change in the statistical distribution of transaction amounts."
            ),
            "recommended_action": (
                "Investigate source data changes and transaction patterns."
            )
        })

    # Build investigation summary
    high_count = sum(
        1 for i in incidents if i["severity"] == "High"
    )

    medium_count = sum(
        1 for i in incidents if i["severity"] == "Medium"
    )

    if not incidents:
        overall_status = "No issues detected"
    elif high_count:
        overall_status = "Critical investigation required"
    else:
        overall_status = "Investigation recommended"

    report = {
        "timestamp": datetime.now().isoformat(),
        "project": "DataPulse",
        "overall_status": overall_status,
        "total_incidents": len(incidents),
        "high_severity_incidents": high_count,
        "medium_severity_incidents": medium_count,
        "incidents": incidents,
        "investigation_note": (
            "These are rule-based diagnostic hypotheses. "
            "They require source-level verification and do not "
            "establish definitive causation."
        )
    }

    return report


def run_root_cause_analysis():

    print("\n========== DATAPULSE ROOT CAUSE ENGINE ==========\n")

    quality = load_report(QUALITY_FILE)
    anomaly = load_report(ANOMALY_FILE)

    report = analyze_root_cause(quality, anomaly)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w") as file:
        json.dump(report, file, indent=4)

    print("Investigation completed!")
    print(f"\nOverall status: {report['overall_status']}")
    print(f"Total incidents: {report['total_incidents']}")
    print(
        f"High severity: {report['high_severity_incidents']}"
    )
    print(
        f"Medium severity: {report['medium_severity_incidents']}"
    )

    print("\nDetected incidents:")

    for incident in report["incidents"]:
        print(f"\nIssue: {incident['issue']}")
        print(f"Severity: {incident['severity']}")
        print(f"Evidence: {incident['evidence']}")
        print(f"Likely cause: {incident['likely_cause']}")
        print(f"Action: {incident['recommended_action']}")

    print("\nReport saved to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    run_root_cause_analysis()
