# DataPulse

DataPulse is a Python data-quality and transaction-repair project. It demonstrates how a data pipeline can detect common data problems, investigate likely causes, repair or quarantine invalid records, and validate the resulting output. The project is being prepared for the Nightshift Hackathon, sponsored by Sonar and Future AGI.

> **Project status:** The seven-stage local data pipeline is implemented. Omega autonomous orchestration and SonarQube Cloud analysis are planned integrations, not currently configured features.

## Problem statement

Transaction data can contain missing identifiers, duplicate records, invalid values, outliers, and changes in its schema or distributions. These issues can undermine downstream analysis. DataPulse provides a repeatable demonstration pipeline that identifies such problems, preserves questionable records for review, and reports whether repaired data passes validation.

The included transaction data is synthetic. It is intended for demonstration and development, not for representing real customers or production financial records.

## Architecture

The project is organized as a sequence of Python scripts coordinated by `orchestration/run_pipeline.py`:

```text
Synthetic CSV inputs
        |
        v
1. ETL pipeline --------------------> DuckDB tables
        |
        v
2. Data quality checks ------------> quality_report.json
        |
        v
3. Anomaly detection --------------> anomaly_report.json
        |
        v
4. Root-cause analysis ------------> root_cause_report.json
        |
        v
5. Data quality agent -------------> ai_quality_analysis.json
        |
        v
6. Repair agent -------------------> repaired / quarantined CSVs + audit
        |
        v
7. Validation agent ---------------> validation_report.json

Streamlit dashboard: dashboard/app.py
```

### Existing seven pipeline stages

1. **ETL pipeline** (`pipeline/etl_pipeline.py`): reads the faulty transaction CSV, standardizes its schema and data types, and loads raw and standardized tables into DuckDB.
2. **Data quality checks** (`detection/quality_checks.py`): reports missing values, duplicate IDs, schema differences, invalid values, outliers, and completeness.
3. **Anomaly detection** (`detection/anomaly_detection.py`): compares the synthetic clean baseline with the faulty input using outlier checks and distribution-drift measures.
4. **Root-cause analysis** (`detection/root_cause.py`): creates rule-based diagnostic hypotheses and recommended investigations. These are suggestions, not verified causes.
5. **Data quality agent** (`agents/data_quality_agent.py`): summarizes quality and anomaly findings as prioritized incidents. This is currently rule-based, not a generative AI agent.
6. **Repair agent** (`agents/repair_agent.py`): writes acceptable records to a repaired dataset, quarantines records that fail checks, flags statistical outliers for review, and creates an audit report.
7. **Validation agent** (`agents/validation_agent.py`): checks the repaired data and verifies that repaired and quarantined record counts conserve the original count.

The orchestrator saves the current pipeline execution status in `reports/pipeline_execution.json`. `agents/execution_history.py` can separately append that report to the execution-history file.

## Technology stack

- Python
- pandas and NumPy for data processing
- DuckDB for local analytical storage
- Streamlit for the dashboard
- scikit-learn and SciPy, included in the pinned dependency list
- Optional standalone Gemini and Groq API connection-test scripts in `agents/`; these scripts need their corresponding client packages and API keys to run and are not pipeline stages

See [`requirements.txt`](requirements.txt) for the project's pinned Python dependencies.

## Installation

Use Python 3.10 or newer, then create an isolated environment from the project directory.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The project includes `data/clean_transactions.csv` and `data/faulty_transactions.csv` as synthetic input samples. To regenerate them, run:

```bash
python data/generate_data.py
```

This replaces the generated input CSVs with deterministic synthetic data.

## Running DataPulse

Run all seven stages from the project root:

```bash
python orchestration/run_pipeline.py
```

Start the dashboard in a separate terminal:

```bash
streamlit run dashboard/app.py
```

The pipeline writes its database and generated reports locally. These generated artifacts are excluded from Git by the project `.gitignore`.

## Nightshift Hackathon objectives

The hackathon goal is to build a small autonomous team of AI agents that can perform developer work overnight. The planned project direction is:

- **Tirion by Sonar:** AI-assisted coding during development.
- **Omega by Future AGI:** planned long-running agent orchestration, persistent execution tracking, and interruption/recovery demonstration. Omega is not yet integrated in this repository.
- **SonarQube Cloud:** planned code-quality and security analysis with a passing quality gate. No SonarQube Cloud configuration or result is currently included.
- **Long-running execution:** demonstrate at least six hours of autonomous work with durable logs and checkpoints.
- **Recovery demonstration:** interrupt an execution and show that it can recover from saved state.
- **Short demo:** record a project demonstration under three minutes.

These are objectives, not claims that the integrations or demonstrations are already complete. The existing DataPulse pipeline should remain the data-workload foundation rather than being unnecessarily rebuilt as the hackathon agent orchestrator.

## Repository hygiene and security

- Do not commit API keys, passwords, access tokens, or populated `.env` files.
- The optional Gemini/Groq scripts read credentials from `GEMINI_API_KEY` and `GROQ_API_KEY` environment variables. Never place real keys in source code or commit history.
- `.venv/`, local Omega state, local databases, logs, and generated pipeline reports are excluded by `.gitignore`.
- The clean and faulty CSVs are synthetic reproducible input samples and are retained for a ready-to-run project. Review them before publication if their contents or size changes.

## Current limitations

- The agents in the data pipeline are deterministic, rule-based scripts; autonomous developer-work agents are not yet present.
- Pipeline execution history is a separate recording step and the current orchestrator does not resume from a checkpoint.
- The `tests/` directory is currently empty; standalone model connection scripts are not automated pipeline tests.
- Omega orchestration and SonarQube Cloud integration remain planned work.
