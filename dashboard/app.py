import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# DataPulse 1.0: dashboard + analytics + final verification
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
PIPELINE = ROOT / "orchestration" / "run_pipeline.py"
HISTORY_SCRIPT = ROOT / "agents" / "execution_history.py"
HISTORY = REPORTS / "execution_history.json"

REPORT_FILES = {
    "Quality": REPORTS / "quality_report.json",
    "Anomaly": REPORTS / "anomaly_report.json",
    "Root Cause": REPORTS / "root_cause_report.json",
    "AI Analysis": REPORTS / "ai_quality_analysis.json",
    "Repair Audit": REPORTS / "repair_audit.json",
    "Validation": REPORTS / "validation_report.json",
    "Pipeline Execution": REPORTS / "pipeline_execution.json",
}

st.set_page_config(
    page_title="DataPulse | Intelligence Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Accessible light theme: strong contrast and readable labels.
st.markdown("""
<style>
.stApp { background:#f3f6fc; color:#172b4d; }
[data-testid="stSidebar"] { background:#e8eef8; }
[data-testid="stSidebar"] * { color:#17365d; }
h1,h2,h3 { color:#17365d !important; }
[data-testid="stMetric"] {
  background:#fff; border:1px solid #d9e2ef; border-radius:13px;
  padding:16px; box-shadow:0 3px 12px rgba(23,54,93,.05);
}
[data-testid="stMetricLabel"] { color:#526580 !important; }
[data-testid="stMetricValue"] { color:#123b72 !important; }
.stButton button,.stDownloadButton button { border-radius:9px; min-height:2.5rem; }
.stButton button[kind="primary"] { background:#1769e0; color:white; }
</style>
""", unsafe_allow_html=True)


def read_json(path):
    try:
        if path.exists():
            with path.open("r", encoding="utf-8") as f:
                value = json.load(f)
            return value if isinstance(value, (dict, list)) else {}
    except (OSError, ValueError, UnicodeError):
        pass
    return {}


def read_csv(path):
    try:
        return pd.read_csv(path) if path.exists() else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def num(data, *keys, default=0):
    if not isinstance(data, dict):
        return default
    for key in keys:
        try:
            value = data.get(key)
            if value is not None and not isinstance(value, bool):
                return float(value)
        except (TypeError, ValueError):
            continue
    return default


def fmt(value):
    try:
        return f"{int(float(value)):,}"
    except (TypeError, ValueError):
        return "0"


def status_of(run):
    return str(run.get("overall_status", run.get("status", "UNKNOWN"))).upper()


def run_duration(run):
    return num(run, "total_duration_seconds", "duration_seconds")


def stage_dataframe(report):
    stages = report.get("stages", []) if isinstance(report, dict) else []
    rows = []
    for stage in stages if isinstance(stages, list) else []:
        if isinstance(stage, dict):
            rows.append({
                "Stage": stage.get("name", "Unknown"),
                "Script": stage.get("script", ""),
                "Status": str(stage.get("status", "UNKNOWN")).upper(),
                "Duration (seconds)": num(stage, "duration_seconds"),
            })
    return pd.DataFrame(rows)


def download_json(label, path):
    if path.exists():
        st.download_button(
            label, data=path.read_bytes(), file_name=path.name,
            mime="application/json", key=f"download_{path.name}"
        )


# Load current report files on every Streamlit rerun.
reports = {name: read_json(path) for name, path in REPORT_FILES.items()}
quality = reports["Quality"]
anomaly = reports["Anomaly"]
root_cause = reports["Root Cause"]
ai_analysis = reports["AI Analysis"]
repair = reports["Repair Audit"]
validation = reports["Validation"]
execution = reports["Pipeline Execution"]
history_data = read_json(HISTORY)
history = history_data if isinstance(history_data, list) else []

repaired = read_csv(DATA / "repaired_transactions.csv")
quarantined = read_csv(DATA / "quarantined_transactions.csv")
completeness = max(0, min(100, num(quality, "completeness_percentage")))

success_count = sum(status_of(run) == "SUCCESS" for run in history)
failed_count = len(history) - success_count
reliability = (success_count / len(history) * 100) if history else 0
durations = [run_duration(run) for run in history]
avg_duration = sum(durations) / len(durations) if durations else 0
latest_status = status_of(history[-1]) if history else str(
    execution.get("overall_status", "UNKNOWN")
).upper()

# Sidebar navigation and pipeline controls.
st.sidebar.title("📊 DataPulse")
st.sidebar.caption("Intelligent Data Quality Platform")
st.sidebar.divider()

pages = [
    "Overview", "Agent Activity", "Execution History", "Advanced Analytics",
    "Data Quality", "Anomaly Detection", "Root Cause Analysis",
    "Data Repair", "Validation", "Final Verification", "Reports"
]
page = st.sidebar.radio("NAVIGATION", pages)

st.sidebar.divider()
st.sidebar.subheader("Pipeline Control")

if st.sidebar.button("▶ Run Complete Pipeline", type="primary", use_container_width=True):
    if not PIPELINE.exists():
        st.sidebar.error("Pipeline script not found.")
    else:
        with st.spinner("Running the complete DataPulse pipeline..."):
            result = subprocess.run(
                [sys.executable, str(PIPELINE)], cwd=str(ROOT),
                capture_output=True, text=True, check=False
            )
            st.session_state["pipeline_output"] = (
                (result.stdout or "") + "\n" + (result.stderr or "")
            )
            st.session_state["pipeline_success"] = result.returncode == 0

            # Keep the project's existing history recorder workflow.
            if result.returncode == 0 and HISTORY_SCRIPT.exists():
                history_result = subprocess.run(
                    [sys.executable, str(HISTORY_SCRIPT)], cwd=str(ROOT),
                    capture_output=True, text=True, check=False
                )
                st.session_state["history_output"] = (
                    (history_result.stdout or "") + "\n" +
                    (history_result.stderr or "")
                )
                st.session_state["history_success"] = history_result.returncode == 0
        st.rerun()

if st.sidebar.button("↻ Refresh Dashboard", use_container_width=True):
    st.rerun()

st.sidebar.divider()
st.sidebar.caption("DataPulse 1.0 | Data Science + Data Engineering")

# Common page header and last-run console output.
st.title("📊 DataPulse")
st.markdown("### Intelligent Data Quality & Anomaly Monitoring Platform")
st.caption("Monitor · Detect · Investigate · Repair · Validate · Improve")
st.divider()

if "pipeline_output" in st.session_state:
    with st.expander("Latest Pipeline Output"):
        if st.session_state.get("pipeline_success"):
            st.success("Pipeline completed successfully.")
        else:
            st.error("Pipeline execution failed. Review the output.")
        st.code(st.session_state["pipeline_output"][-12000:] or "No console output.")
        if st.session_state.get("history_output"):
            st.caption("Execution history recorder")
            st.code(st.session_state["history_output"][-4000:])


# 1. OVERVIEW
if page == "Overview":
    st.subheader("Platform Overview")
    a, b, c, d = st.columns(4)
    a.metric("Total Transactions", fmt(num(quality, "total_records")))
    b.metric("Data Completeness", f"{completeness:.2f}%")
    c.metric("Repaired Records", fmt(len(repaired)))
    d.metric("Quarantined Records", fmt(len(quarantined)))

    st.divider()
    st.subheader("Pipeline Health")
    validation_status = str(validation.get("validation_status", "UNKNOWN")).upper()
    if validation_status == "PASSED":
        st.success("All reported validation checks passed.")
    else:
        st.warning(f"Validation status: {validation_status}")

    a, b, c = st.columns(3)
    a.metric("Checks Passed", validation.get("checks_passed", 0))
    b.metric("Checks Failed", validation.get("checks_failed", 0))
    c.metric("Latest Pipeline Status", latest_status)

    st.subheader("Repaired vs Quarantined Records")
    distribution = pd.DataFrame({
        "Record Type": ["Repaired", "Quarantined"],
        "Records": [len(repaired), len(quarantined)]
    })
    if distribution["Records"].sum():
        st.bar_chart(distribution.set_index("Record Type"))
    else:
        st.info("Run the pipeline to generate repaired and quarantined CSV files.")

    st.subheader("Execution Summary")
    a, b, c = st.columns(3)
    a.metric("Recorded Runs", len(history))
    b.metric("Run Success Rate", f"{reliability:.1f}%")
    c.metric("Average Runtime", f"{avg_duration:.2f}s")

    if history:
        recent = pd.DataFrame([{
            "Run": i, "Status": status_of(run),
            "Duration (seconds)": run_duration(run),
            "Run ID": run.get("run_id", "N/A")
        } for i, run in enumerate(history[-5:], start=max(1, len(history)-4))])
        st.subheader("Recent Pipeline Runs")
        st.dataframe(recent, use_container_width=True, hide_index=True)


# 2. AGENT ACTIVITY
elif page == "Agent Activity":
    st.subheader("Agent Activity Monitor")
    if not execution:
        st.warning("Pipeline execution report unavailable. Run the pipeline first.")
    else:
        stage_df = stage_dataframe(execution)
        total = int(num(execution, "total_stages", default=len(stage_df)))
        completed = int(num(execution, "completed_stages"))
        failed = int(num(execution, "failed_stages"))
        elapsed = num(execution, "total_duration_seconds")
        current_status = str(execution.get("overall_status", "UNKNOWN")).upper()

        if current_status == "SUCCESS":
            st.success("All pipeline stages completed successfully.")
        else:
            st.warning(f"Pipeline status: {current_status}")

        a, b, c, d = st.columns(4)
        a.metric("Total Stages", total)
        b.metric("Completed", completed)
        c.metric("Failed", failed)
        d.metric("Execution Time", f"{elapsed:.2f}s")
        st.progress(min(completed / total, 1) if total else 0)

        st.subheader("Stage Execution Details")
        if not stage_df.empty:
            st.dataframe(stage_df, use_container_width=True, hide_index=True)
            st.subheader("Stage Performance")
            st.bar_chart(stage_df.set_index("Stage")["Duration (seconds)"])
            for stage in execution.get("stages", []):
                if isinstance(stage, dict):
                    with st.expander(stage.get("name", "Stage details")):
                        st.json(stage)
        else:
            st.info("No stage-level details were included in the report.")


# 3. EXECUTION HISTORY
elif page == "Execution History":
    st.subheader("Pipeline Execution History")
    if not history:
        st.info("No execution history recorded yet.")
    else:
        a, b, c, d = st.columns(4)
        a.metric("Total Runs", len(history))
        b.metric("Successful Runs", success_count)
        c.metric("Failed Runs", failed_count)
        d.metric("Reliability", f"{reliability:.1f}%")

        trend = pd.DataFrame({
            "Run": [f"Run {i}" for i in range(1, len(history)+1)],
            "Duration (seconds)": durations
        })
        st.subheader("Execution Time Trend")
        st.line_chart(trend.set_index("Run"))

        rows = [{
            "Run": i, "Run ID": run.get("run_id", "N/A"),
            "Status": status_of(run),
            "Completed Stages": run.get("completed_stages", 0),
            "Failed Stages": run.get("failed_stages", 0),
            "Duration (seconds)": run_duration(run),
            "Saved At": run.get("history_saved_at", "N/A")
        } for i, run in enumerate(history, 1)]
        history_df = pd.DataFrame(rows)
        st.subheader("Historical Execution Records")
        st.dataframe(history_df, use_container_width=True, hide_index=True)

        a, b = st.columns(2)
        a.download_button(
            "Download History CSV", history_df.to_csv(index=False).encode("utf-8"),
            "execution_history.csv", "text/csv", use_container_width=True
        )
        b.download_button(
            "Download History JSON",
            json.dumps(history, indent=4, ensure_ascii=False),
            "execution_history.json", "application/json", use_container_width=True
        )

        st.subheader("Individual Run Details")
        for index, run in enumerate(reversed(history), 1):
            with st.expander(f"Execution record {len(history)-index+1}"):
                st.json(run)


# 4. ADVANCED ANALYTICS
elif page == "Advanced Analytics":
    st.subheader("Advanced Analytics")
    st.caption("Historical reliability, execution speed and current data-quality indicators.")

    if history:
        analytics = pd.DataFrame([{
            "Run": f"Run {i}",
            "Status": status_of(run),
            "Duration (seconds)": run_duration(run),
            "Completed Stages": num(run, "completed_stages"),
            "Failed Stages": num(run, "failed_stages")
        } for i, run in enumerate(history, 1)])

        a, b, c, d = st.columns(4)
        a.metric("Reliability", f"{reliability:.1f}%")
        b.metric("Average Runtime", f"{analytics['Duration (seconds)'].mean():.2f}s")
        c.metric("Fastest Runtime", f"{analytics['Duration (seconds)'].min():.2f}s")
        d.metric("Latest Runtime", f"{analytics['Duration (seconds)'].iloc[-1]:.2f}s")

        st.subheader("Execution Duration Trend")
        st.line_chart(analytics.set_index("Run")["Duration (seconds)"])

        st.subheader("Successful vs Failed Runs")
        counts = analytics["Status"].value_counts().rename_axis("Status").to_frame("Runs")
        st.bar_chart(counts)

        st.subheader("Stage Completion Trend")
        st.line_chart(analytics.set_index("Run")[["Completed Stages", "Failed Stages"]])
        st.dataframe(analytics, use_container_width=True, hide_index=True)

        if len(analytics) > 1:
            difference = analytics["Duration (seconds)"].iloc[-1] - analytics["Duration (seconds)"].iloc[0]
            if difference < 0:
                st.success(f"Latest run is {abs(difference):.2f}s faster than the first recorded run.")
            elif difference > 0:
                st.info(f"Latest run is {difference:.2f}s slower than the first recorded run.")
            else:
                st.info("Latest run duration matches the first recorded run.")
    else:
        st.info("Run the pipeline more than once to populate historical analytics.")

    st.divider()
    st.subheader("Current Data Quality Indicators")
    a, b, c, d = st.columns(4)
    a.metric("Completeness", f"{completeness:.2f}%")
    b.metric("Duplicate Transactions", fmt(num(
        quality, "duplicate_transaction_ids", "duplicate_transactions"
    )))
    c.metric("Outliers", fmt(num(quality, "outlier_count")))
    d.metric("Quarantined Records", fmt(len(quarantined)))

    issues = pd.DataFrame([
        {"Issue": "Duplicates", "Count": num(quality, "duplicate_transaction_ids", "duplicate_transactions")},
        {"Issue": "Invalid amounts", "Count": num(quality, "invalid_amounts")},
        {"Issue": "Invalid quantities", "Count": num(quality, "invalid_quantities")},
        {"Issue": "Invalid dates", "Count": num(quality, "invalid_dates")},
        {"Issue": "Outliers", "Count": num(quality, "outlier_count")}
    ])
    st.bar_chart(issues.set_index("Issue"))
    st.caption("Quality indicators are read from the latest saved quality report.")


# 5. DATA QUALITY
elif page == "Data Quality":
    st.subheader("Data Quality Monitoring")
    a, b = st.columns(2)
    a.metric("Total Records", fmt(num(quality, "total_records")))
    b.metric("Completeness", f"{completeness:.2f}%")

    st.subheader("Missing Values")
    missing = quality.get("missing_values", {})
    if isinstance(missing, dict) and missing:
        missing_df = pd.DataFrame(
            list(missing.items()), columns=["Column", "Missing Records"]
        )
        st.bar_chart(missing_df.set_index("Column"))
        st.dataframe(missing_df, use_container_width=True, hide_index=True)
    else:
        st.success("No missing-value counts were reported.")

    st.subheader("Quality Metrics")
    metrics = pd.DataFrame([
        {"Issue": "Duplicate Transactions", "Count": num(quality, "duplicate_transaction_ids", "duplicate_transactions")},
        {"Issue": "Invalid Amounts", "Count": num(quality, "invalid_amounts")},
        {"Issue": "Invalid Quantities", "Count": num(quality, "invalid_quantities")},
        {"Issue": "Invalid Dates", "Count": num(quality, "invalid_dates")},
        {"Issue": "Outliers", "Count": num(quality, "outlier_count")}
    ])
    st.dataframe(metrics, use_container_width=True, hide_index=True)
    st.subheader("Schema Drift")
    st.json(quality.get("schema_drift", {}))


# 6. ANOMALY DETECTION
elif page == "Anomaly Detection":
    st.subheader("Anomaly Detection")
    if not anomaly:
        st.warning("Anomaly report unavailable. Run the pipeline first.")
    else:
        a, b, c, d = st.columns(4)
        a.metric("Baseline Records", fmt(num(anomaly, "baseline_records")))
        b.metric("Current Records", fmt(num(anomaly, "current_records")))
        b_delta = num(anomaly, "current_records") - num(anomaly, "baseline_records")
        b.metric if False else None
        c.metric("Z-Score Outliers", fmt(num(anomaly, "zscore_outliers")))
        d.metric("IQR Outliers", fmt(num(anomaly, "iqr_outliers")))

        st.subheader("Outlier Method Comparison")
        outlier_df = pd.DataFrame({
            "Method": ["Z-Score", "IQR"],
            "Outliers": [num(anomaly, "zscore_outliers"), num(anomaly, "iqr_outliers")]
        })
        st.bar_chart(outlier_df.set_index("Method"))

        st.subheader("Distribution Drift")
        a, b = st.columns(2)
        a.metric("Transaction Amount PSI", f"{num(anomaly, 'transaction_amount_psi'):.4f}")
        b.metric("Product Category PSI", f"{num(anomaly, 'product_category_psi'):.4f}")
        with st.expander("Full Anomaly Report"):
            st.json(anomaly)


# 7. ROOT CAUSE
elif page == "Root Cause Analysis":
    st.subheader("Root Cause Analysis")
    if root_cause:
        st.json(root_cause)
    else:
        st.info("Root-cause report is not available yet.")
    st.subheader("AI Quality Analysis")
    if ai_analysis:
        st.json(ai_analysis)
    else:
        st.info("AI quality analysis is not available yet.")


# 8. DATA REPAIR
elif page == "Data Repair":
    st.subheader("Data Repair & Quarantine")
    a, b = st.columns(2)
    a.metric("Repaired Records", fmt(len(repaired)))
    b.metric("Quarantined Records", fmt(len(quarantined)))
    st.subheader("Repair Audit")
    if repair:
        st.json(repair)
    else:
        st.info("Repair audit report is not available yet.")

    if not repaired.empty:
        st.subheader("Repaired Dataset Preview")
        st.dataframe(repaired.head(100), use_container_width=True, hide_index=True)
        st.download_button(
            "Download Repaired CSV", repaired.to_csv(index=False).encode("utf-8"),
            "repaired_transactions.csv", "text/csv"
        )
    else:
        st.info("Repaired dataset CSV is not available yet.")

    if not quarantined.empty:
        st.subheader("Quarantined Dataset Preview")
        st.dataframe(quarantined.head(100), use_container_width=True, hide_index=True)
        st.download_button(
            "Download Quarantined CSV", quarantined.to_csv(index=False).encode("utf-8"),
            "quarantined_transactions.csv", "text/csv"
        )
    else:
        st.info("Quarantined dataset CSV is not available yet.")


# 9. VALIDATION
elif page == "Validation":
    st.subheader("Data Validation")
    if not validation:
        st.warning("Validation report unavailable. Run the pipeline first.")
    else:
        validation_status = str(validation.get("validation_status", "UNKNOWN")).upper()
        if validation_status == "PASSED":
            st.success("All reported validation checks passed.")
        else:
            st.error(f"Validation status: {validation_status}")

        a, b = st.columns(2)
        a.metric("Passed Checks", validation.get("checks_passed", 0))
        b.metric("Failed Checks", validation.get("checks_failed", 0))
        results = validation.get("results", [])
        if isinstance(results, list) and results:
            st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
        else:
            st.info("No individual check results were included in the report.")


# 10. FINAL VERIFICATION
elif page == "Final Verification":
    st.subheader("DataPulse Final Verification")
    st.caption("Checks project artifacts and saved results; it does not replace a fresh pipeline run.")

    checks = [
        ("Master pipeline script", PIPELINE.exists(), "orchestration/run_pipeline.py"),
        ("Quality report", REPORT_FILES["Quality"].exists(), "reports/quality_report.json"),
        ("Anomaly report", REPORT_FILES["Anomaly"].exists(), "reports/anomaly_report.json"),
        ("Root-cause report", REPORT_FILES["Root Cause"].exists(), "reports/root_cause_report.json"),
        ("AI analysis report", REPORT_FILES["AI Analysis"].exists(), "reports/ai_quality_analysis.json"),
        ("Repair audit report", REPORT_FILES["Repair Audit"].exists(), "reports/repair_audit.json"),
        ("Validation report", REPORT_FILES["Validation"].exists(), "reports/validation_report.json"),
        ("Pipeline execution report", REPORT_FILES["Pipeline Execution"].exists(), "reports/pipeline_execution.json"),
        ("Execution history", HISTORY.exists(), "reports/execution_history.json")
    ]
    passed = sum(bool(item[1]) for item in checks)
    a, b, c = st.columns(3)
    a.metric("Project Artifacts Found", f"{passed}/{len(checks)}")
    b.metric("Recorded Runs", len(history))
    c.metric("Historical Reliability", f"{reliability:.1f}%")

    for label, exists, filename in checks:
        if exists:
            st.success(f"PASS — {label}: {filename}")
        else:
            st.warning(f"MISSING — {label}: {filename}")

    validation_status = str(validation.get("validation_status", "UNKNOWN")).upper()
    if validation_status == "PASSED":
        st.success("Data validation report: PASSED")
    elif validation:
        st.error(f"Data validation report: {validation_status}")
    else:
        st.warning("Data validation report has not been generated.")

    if latest_status == "SUCCESS":
        st.success("Latest recorded pipeline status: SUCCESS")
    else:
        st.warning(f"Latest recorded pipeline status: {latest_status}")


# 11. REPORTS
elif page == "Reports":
    st.subheader("DataPulse Reports Centre")
    for name, path in REPORT_FILES.items():
        with st.expander(name):
            if path.exists():
                st.json(read_json(path))
                download_json(f"Download {name}", path)
            else:
                st.warning("Report not generated yet.")

    with st.expander("Execution History"):
        if HISTORY.exists():
            st.json(read_json(HISTORY))
            download_json("Download Execution History", HISTORY)
        else:
            st.info("Execution history file has not been generated yet.")


# Footer
st.divider()
st.markdown("""
<div style="text-align:center;color:#5d6b82;padding:12px;">
  <h3>📊 DataPulse 1.0</h3>
  Intelligent Data Quality & Anomaly Monitoring Platform<br>
  Python · Pandas · DuckDB · Scikit-learn · Streamlit
</div>
""", unsafe_allow_html=True)
