
import json
from pathlib import Path
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_DIR / "reports"

HISTORY_FILE = REPORT_DIR / "execution_history.json"
CURRENT_FILE = REPORT_DIR / "pipeline_execution.json"


def save_execution_history():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    if not CURRENT_FILE.exists():
        print("No pipeline execution report found.")
        return

    with open(CURRENT_FILE, "r", encoding="utf-8") as f:
        current = json.load(f)

    if HISTORY_FILE.exists():
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
    else:
        history = []

    if not isinstance(history, list):
        history = []

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    current["run_id"] = run_id
    current["history_saved_at"] = datetime.now().isoformat()

    history.append(current)

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)

    print("Execution history saved!")
    print("Total recorded runs:", len(history))


if __name__ == "__main__":
    save_execution_history()
