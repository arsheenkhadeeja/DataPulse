
import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime
import time


# ==========================================
# DATAPULSE MASTER ORCHESTRATOR
# WITH EXECUTION MONITORING
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

REPORTS_DIR = PROJECT_DIR / "reports"
LOGS_DIR = PROJECT_DIR / "logs"

EXECUTION_REPORT = REPORTS_DIR / "pipeline_execution.json"

stages = [
    ("ETL PIPELINE", "pipeline/etl_pipeline.py"),

    ("DATA QUALITY ENGINE", "detection/quality_checks.py"),

    ("ANOMALY DETECTION", "detection/anomaly_detection.py"),

    ("ROOT CAUSE ANALYSIS", "detection/root_cause.py"),

    ("DATA QUALITY AGENT", "agents/data_quality_agent.py"),

    ("DATA REPAIR AGENT", "agents/repair_agent.py"),

    ("DATA VALIDATION AGENT", "agents/validation_agent.py"),
]


# ==========================================
# SAVE EXECUTION REPORT
# ==========================================

def save_execution(data):

    REPORTS_DIR.mkdir(exist_ok=True)
    LOGS_DIR.mkdir(exist_ok=True)

    temp_file = EXECUTION_REPORT.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:

        json.dump(data, file, indent=4)

    temp_file.replace(EXECUTION_REPORT)


# ==========================================
# RUN INDIVIDUAL STAGE
# ==========================================

def run_stage(name, relative_path, stage_info, execution):

    script = PROJECT_DIR / relative_path

    print("\n" + "=" * 55)
    print(f"RUNNING: {name}")
    print("=" * 55)

    stage_info["status"] = "RUNNING"
    stage_info["started_at"] = datetime.now().astimezone().isoformat()

    save_execution(execution)

    start = time.perf_counter()

    try:

        if not script.exists():

            raise FileNotFoundError(
                f"Required script not found: {script}"
            )

        result = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(PROJECT_DIR),
            check=False
        )

        if result.returncode != 0:

            raise RuntimeError(
                f"{name} failed with exit code {result.returncode}"
            )

        stage_info["status"] = "SUCCESS"

        print(f"\nSUCCESS: {name}")

    except Exception as error:

        stage_info["status"] = "FAILED"

        stage_info["error"] = str(error)

        raise

    finally:

        stage_info["duration_seconds"] = round(
            time.perf_counter() - start, 3
        )

        stage_info["completed_at"] = (
            datetime.now().astimezone().isoformat()
        )

        save_execution(execution)


# ==========================================
# MAIN ORCHESTRATOR
# ==========================================

def main():

    start_time = datetime.now().astimezone()

    start_clock = time.perf_counter()

    execution = {

        "project": "DataPulse",

        "started_at": start_time.isoformat(),

        "completed_at": None,

        "overall_status": "RUNNING",

        "total_stages": len(stages),

        "completed_stages": 0,

        "failed_stages": 0,

        "total_duration_seconds": 0,

        "stages": [

            {
                "name": name,
                "script": path,
                "status": "PENDING",
                "duration_seconds": 0
            }

            for name, path in stages
        ]
    }

    print("\n")
    print("=" * 55)
    print("       DATAPULSE MASTER ORCHESTRATOR")
    print("=" * 55)

    print("Project:", PROJECT_DIR)

    print(
        "Started:",
        start_time.strftime("%Y-%m-%d %H:%M:%S")
    )

    save_execution(execution)

    try:

        for index, (name, path) in enumerate(stages):

            run_stage(
                name,
                path,
                execution["stages"][index],
                execution
            )

            execution["completed_stages"] += 1

            save_execution(execution)

        execution["overall_status"] = "SUCCESS"

        print("\n")
        print("=" * 55)
        print("       DATAPULSE PIPELINE COMPLETED")
        print("=" * 55)

        for index, stage in enumerate(execution["stages"], 1):

            print(
                f"{index}. {stage['name']} - "
                f"{stage['status']} - "
                f"{stage['duration_seconds']:.2f}s"
            )

        print("\nGenerated reports:")

        if REPORTS_DIR.exists():

            for report in sorted(REPORTS_DIR.glob("*.json")):

                print(" -", report.name)

        print("\nDataPulse execution successful!")

    except Exception as error:

        execution["overall_status"] = "FAILED"

        execution["failed_stages"] = 1

        print("\n")
        print("=" * 55)
        print("       DATAPULSE PIPELINE STOPPED")
        print("=" * 55)

        print("Error:", type(error).__name__)

        print("Details:", str(error))

    finally:

        execution["completed_at"] = (
            datetime.now().astimezone().isoformat()
        )

        execution["total_duration_seconds"] = round(
            time.perf_counter() - start_clock, 3
        )

        save_execution(execution)

        print("\nExecution monitoring report saved to:")

        print(EXECUTION_REPORT)

    if execution["overall_status"] != "SUCCESS":

        sys.exit(1)


if __name__ == "__main__":

    main()
