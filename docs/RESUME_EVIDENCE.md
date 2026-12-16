# Verified Resume Evidence

## Software Engineering Bullets

- **Architected a full-stack financial analytics & demo trading platform** (React 19, Vite 8, Express 4, FastAPI, PostgreSQL 16), replacing client-side API keys with a session-authenticated Express proxy (`/api/analytics/*`) and enforcing serializable `SELECT ... FOR UPDATE` row-locked order execution with `Idempotency-Key` replay protection.
- **Remediated repository hygiene and CI/CD security** by untracking 50,375 `node_modules`/build files, converting write-back GitHub Actions workflows to read-only verification, and achieving 0 high/critical vulnerabilities across `npm audit` and `pip-audit`.
- **Built a 10-module enterprise React analyst dashboard** (`FinSightAnalyst.jsx`) featuring Chart.js visualizations, regional/channel filters, grounded AI Q&A, and one-click multi-sheet Excel report downloads.

## Data Engineering & Analytics Bullets

- **Engineered an idempotent multi-format ETL pipeline** (`analytics/pipeline.py`) supporting CSV, JSON, and Parquet with SHA-256 data lineage, incremental checkpointing, invalid-record quarantine, data profiling, and automated source-to-warehouse reconciliation, ingesting **1,000,000 synthetic transactions** into a PostgreSQL star schema (`22.6s` fact load).
- **Developed a Power BI semantic model** (16 DAX measures, Power Query M scripts, 5 star-schema relationships, validation SQL) and an automated **8-sheet Excel workbook generator** (`openpyxl`) with 43 live reconciliation formulas, conditional formatting, and charts.
- **Validated 5 ML & AI analytics suites** with strict chronological/group splits and baselines (Fraud PR-AUC `0.8385`, Forecasting Ridge MAE `$437.20` vs `$625.99` naive baseline, RFM Silhouette `0.3461`, NLP `74.07%` accuracy, and a 112-question AI analyst eval at `96.43%` pass rate).
