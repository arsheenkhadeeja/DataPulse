
import json
from pathlib import Path
from datetime import datetime


# ==========================================
# DATAPULSE DATA QUALITY AGENT
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_DIR / "reports"

QUALITY_FILE = REPORT_DIR / "quality_report.json"
ANOMALY_FILE = REPORT_DIR / "anomaly_report.json"

OUTPUT_FILE = REPORT_DIR / "ai_quality_analysis.json"


# ==========================================
# LOAD REPORTS
# ==========================================

def load_json(path):

    if not path.exists():
        raise FileNotFoundError(
            f"Required report not found: {path}"
        )

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


# ==========================================
# ANALYZE DATA QUALITY
# ==========================================

def analyze_data():

    print("\n==========================================")
    print("       DATAPULSE DATA QUALITY AGENT")
    print("==========================================")

    quality = load_json(QUALITY_FILE)

    anomaly = (
        load_json(ANOMALY_FILE)
        if ANOMALY_FILE.exists()
        else {}
    )

    incidents = []

    # 1. MISSING VALUES

    missing_values = quality.get("missing_values", {})

    for column, count in missing_values.items():

        if count > 0:

            incidents.append({
                "issue": f"Missing values in {column}",
                "severity": "HIGH" if count > 100 else "MEDIUM",
                "count": count,
                "likely_cause": "Incomplete incoming records.",
                "recommended_action":
                    f"Investigate the source of missing {column} values."
            })

    # 2. DUPLICATE RECORDS

    duplicates = quality.get(
        "duplicate_transaction_ids", 0
    )

    if duplicates > 0:

        incidents.append({
            "issue": "Duplicate transactions",
            "severity": "HIGH",
            "count": duplicates,
            "likely_cause":
                "Repeated ingestion or duplicate source records.",
            "recommended_action":
                "Investigate transaction IDs before deduplication."
        })

    # 3. SCHEMA DRIFT

    schema = quality.get("schema_drift", {})

    missing_columns = schema.get(
        "missing_expected_columns", []
    )

    unexpected_columns = schema.get(
        "unexpected_columns", []
    )

    if missing_columns or unexpected_columns:

        incidents.append({
            "issue": "Schema drift detected",
            "severity": "HIGH",
            "count": len(missing_columns) + len(unexpected_columns),
            "evidence": {
                "missing_columns": missing_columns,
                "unexpected_columns": unexpected_columns
            },
            "likely_cause":
                "Incoming data structure differs from expected schema.",
            "recommended_action":
                "Review source schema changes before processing."
        })

    # 4. INVALID VALUES

    invalid_amounts = quality.get("invalid_amounts", 0)
    invalid_quantities = quality.get("invalid_quantities", 0)
    invalid_dates = quality.get("invalid_dates", 0)

    invalid_total = (
        invalid_amounts +
        invalid_quantities +
        invalid_dates
    )

    if invalid_total > 0:

        incidents.append({
            "issue": "Invalid transaction values",
            "severity": "HIGH",
            "count": invalid_total,
            "likely_cause":
                "Invalid or inconsistent source values.",
            "recommended_action":
                "Validate affected records before loading."
        })

    # 5. STATISTICAL OUTLIERS

    outliers = quality.get("outlier_count", 0)

    if outliers > 0:

        incidents.append({
            "issue": "Statistical outliers",
            "severity": "MEDIUM",
            "count": outliers,
            "likely_cause":
                "Unusually high or low transaction amounts.",
            "recommended_action":
                "Investigate extreme values before deciding whether "
                "they are errors or genuine transactions."
        })

    # 6. DISTRIBUTION DRIFT

    drift_checks = [
        ("transaction_amount_psi", "Transaction amount"),
        ("product_category_psi", "Product category")
    ]

    for key, label in drift_checks:

        psi = anomaly.get(key)

        if psi is not None and psi >= 0.1:

            incidents.append({
                "issue": f"{label} distribution drift",
                "severity": "HIGH" if psi >= 0.25 else "MEDIUM",
                "psi": round(psi, 4),
                "likely_cause":
                    "Incoming data distribution differs from baseline.",
                "recommended_action":
                    "Investigate changes in source data and business patterns."
            })

    # ==========================================
    # PRIORITIZE INCIDENTS
    # ==========================================

    high = sum(
        1 for item in incidents
        if item["severity"] == "HIGH"
    )

    medium = sum(
        1 for item in incidents
        if item["severity"] == "MEDIUM"
    )

    if high > 0:
        status = "CRITICAL - ACTION REQUIRED"

    elif medium > 0:
        status = "WARNING - INVESTIGATION REQUIRED"

    else:
        status = "HEALTHY"

    # ==========================================
    # GENERATE ANALYSIS REPORT
    # ==========================================

    result = {

        "project": "DataPulse",

        "generated_at": datetime.now().isoformat(),

        "analysis_type": "Automated rule-based agent",

        "total_records": quality.get("total_records", 0),

        "overall_status": status,

        "total_incidents": len(incidents),

        "high_severity": high,

        "medium_severity": medium,

        "incidents": incidents,

        "summary": (
            f"DataPulse analyzed "
            f"{quality.get('total_records', 0)} records "
            f"and identified {len(incidents)} incident categories. "
            f"{high} require high-priority investigation."
        )
    }

    return result


# ==========================================
# MAIN EXECUTION
# ==========================================

def main():

    try:

        result = analyze_data()

        REPORT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            OUTPUT_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(result, file, indent=4)

        print("\n========== ANALYSIS RESULTS ==========")

        print("Overall status:", result["overall_status"])

        print("Total records:", result["total_records"])

        print("Total incidents:", result["total_incidents"])

        print("High severity:", result["high_severity"])

        print("Medium severity:", result["medium_severity"])

        print("\n========== INCIDENT DETAILS ==========")

        for incident in result["incidents"]:

            print("\nIssue:", incident["issue"])

            print("Severity:", incident["severity"])

            print("Evidence count:", incident.get("count", "N/A"))

            print("Likely cause:", incident["likely_cause"])

            print("Recommended action:",
                  incident["recommended_action"])

        print("\n========== SUMMARY ==========")

        print(result["summary"])

        print("\nAnalysis report generated successfully!")

        print("Saved at:", OUTPUT_FILE)

    except Exception as error:

        print("\nDATAPULSE AGENT ERROR")

        print(type(error).__name__)

        print(str(error))


if __name__ == "__main__":
    main()
