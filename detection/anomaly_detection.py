
import pandas as pd
import numpy as np
import json

from pathlib import Path
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_DIR / "data"
REPORT_DIR = PROJECT_DIR / "reports"

CLEAN_FILE = DATA_DIR / "clean_transactions.csv"
FAULTY_FILE = DATA_DIR / "faulty_transactions.csv"

REPORT_FILE = REPORT_DIR / "anomaly_report.json"


def calculate_psi(expected, actual):
    """Calculate Population Stability Index."""

    expected = np.asarray(expected, dtype=float)
    actual = np.asarray(actual, dtype=float)

    expected = expected / expected.sum()
    actual = actual / actual.sum()

    epsilon = 0.0001

    expected = np.clip(expected, epsilon, None)
    actual = np.clip(actual, epsilon, None)

    return float(
        np.sum(
            (actual - expected) *
            np.log(actual / expected)
        )
    )


def numerical_psi(baseline, current):
    """Compare numerical distributions using baseline bins."""

    baseline = baseline.dropna()
    current = current.dropna()

    if baseline.empty or current.empty:
        return None

    # Create bins based on the baseline distribution
    quantiles = np.linspace(0, 1, 11)

    edges = np.unique(
        baseline.quantile(quantiles).to_numpy()
    )

    if len(edges) < 2:
        return None

    edges[0] = -np.inf
    edges[-1] = np.inf

    baseline_bins = pd.cut(
        baseline, bins=edges, include_lowest=True
    )

    current_bins = pd.cut(
        current, bins=edges, include_lowest=True
    )

    expected = (
        baseline_bins.value_counts(sort=False)
        .to_numpy()
    )

    actual = (
        current_bins.value_counts(sort=False)
        .to_numpy()
    )

    return calculate_psi(expected, actual)


def categorical_psi(baseline, current):
    """Compare categorical distributions."""

    baseline = baseline.fillna("__MISSING__").astype(str)
    current = current.fillna("__MISSING__").astype(str)

    categories = sorted(
        set(baseline.unique()) |
        set(current.unique())
    )

    expected = (
        baseline.value_counts()
        .reindex(categories, fill_value=0)
        .to_numpy()
    )

    actual = (
        current.value_counts()
        .reindex(categories, fill_value=0)
        .to_numpy()
    )

    return calculate_psi(expected, actual)


def run_anomaly_detection():

    print("\n========== DATAPULSE ANOMALY ENGINE ==========\n")

    if not CLEAN_FILE.exists() or not FAULTY_FILE.exists():
        raise FileNotFoundError(
            "Clean or faulty dataset not found."
        )

    # Load baseline and current data
    baseline = pd.read_csv(CLEAN_FILE)
    current = pd.read_csv(FAULTY_FILE)

    # Standardize the changed column name
    current.rename(
        columns={"txn_amount": "transaction_amount"},
        inplace=True
    )

    # Convert numerical fields
    baseline["transaction_amount"] = pd.to_numeric(
        baseline["transaction_amount"], errors="coerce"
    )

    current["transaction_amount"] = pd.to_numeric(
        current["transaction_amount"], errors="coerce"
    )

    baseline_amount = baseline["transaction_amount"].dropna()
    current_amount = current["transaction_amount"].dropna()

    # 1. Z-score detection using baseline statistics
    mean = baseline_amount.mean()
    std = baseline_amount.std()

    z_scores = (
        (current_amount - mean) / std
        if std > 0 else pd.Series(0, index=current_amount.index)
    )

    zscore_outliers = int((z_scores.abs() > 3).sum())

    # 2. IQR detection using baseline boundaries
    q1 = baseline_amount.quantile(0.25)
    q3 = baseline_amount.quantile(0.75)

    iqr = q3 - q1

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    iqr_outliers = int(
        (
            (current_amount < lower_bound) |
            (current_amount > upper_bound)
        ).sum()
    )

    # 3. Numerical distribution drift
    amount_psi = numerical_psi(
        baseline_amount,
        current_amount
    )

    # 4. Categorical distribution drift
    category_psi = categorical_psi(
        baseline["product_category"],
        current["product_category"]
    )

    # Interpret PSI as a heuristic
    def interpret_psi(value):
        if value is None:
            return "Insufficient data"
        if value < 0.1:
            return "Low distribution change"
        if value < 0.25:
            return "Moderate distribution change"
        return "High distribution change"

    report = {
        "timestamp": datetime.now().isoformat(),
        "baseline_records": len(baseline),
        "current_records": len(current),
        "zscore_outliers": zscore_outliers,
        "iqr_outliers": iqr_outliers,
        "iqr_lower_bound": float(lower_bound),
        "iqr_upper_bound": float(upper_bound),
        "transaction_amount_psi": amount_psi,
        "transaction_amount_drift": interpret_psi(amount_psi),
        "product_category_psi": category_psi,
        "product_category_drift": interpret_psi(category_psi)
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with open(REPORT_FILE, "w") as file:
        json.dump(report, file, indent=4)

    # Display results
    print(f"Baseline records: {len(baseline)}")
    print(f"Current records: {len(current)}")

    print("\n1. Z-SCORE DETECTION")
    print(f"Outliers: {zscore_outliers}")

    print("\n2. IQR DETECTION")
    print(f"Outliers: {iqr_outliers}")
    print(f"Lower bound: {lower_bound:.2f}")
    print(f"Upper bound: {upper_bound:.2f}")

    print("\n3. TRANSACTION AMOUNT DRIFT")
    print(f"PSI: {amount_psi}")
    print(f"Interpretation: {interpret_psi(amount_psi)}")

    print("\n4. PRODUCT CATEGORY DRIFT")
    print(f"PSI: {category_psi}")
    print(f"Interpretation: {interpret_psi(category_psi)}")

    print("\nReport saved to:")
    print(REPORT_FILE)

    print("\nDataPulse Anomaly Detection completed!")


if __name__ == "__main__":
    run_anomaly_detection()
