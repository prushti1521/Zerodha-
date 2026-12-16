# Verified Resume Evidence

## Version A — Software Engineering Bullets

- **Architected a full-stack financial analytics & demo trading platform** (React 19, Vite 8, Express 4, FastAPI, PostgreSQL 16), replacing client-side API keys with a session-authenticated Express proxy (`/api/analytics/*`), security headers, rate limiting, and `SELECT ... FOR UPDATE` row-locked order execution with `Idempotency-Key` replay protection.
- **Built a 10-module enterprise React analyst dashboard** (`FinSightAnalyst.jsx`) featuring Chart.js visualizations, regional/channel filters, a fraud alert investigation workflow, grounded AI Q&A, and one-click multi-sheet Excel report downloads.

## Version B — Data Analytics & AI Bullets

- **Engineered an idempotent multi-format ETL pipeline** (`analytics/pipeline.py`) supporting CSV, JSON, and Parquet with SHA-256 data lineage, incremental checkpointing, invalid-record quarantine, data profiling, and automated source-to-warehouse reconciliation, ingesting **1,000,000 synthetic transactions** into a PostgreSQL star schema (`22.6s` fact load).
- **Developed a Power BI semantic model** (16 DAX measures, Power Query M scripts, 5 star-schema relationships, validation SQL) and an automated **8-sheet Excel workbook generator** (`openpyxl`) with 43 live reconciliation formulas, conditional formatting, and charts.
- **Validated 5 ML & statistical suites** with strict chronological/group splits, baselines, and SciPy hypothesis tests (Fraud PR-AUC `0.8385`, Forecasting Ridge MAE `$437.20` vs `$625.99` naive baseline, RFM Silhouette `0.3461`, NLP `74.07%` accuracy, Welch's t-test & Chi-square).
- **Built a read-only grounded AI financial analyst** (`analytics/assistant.py`) with prompt-injection defenses and `SET TRANSACTION READ ONLY` SQL enforcement, achieving **96.43% pass rate (108/112)** on a curated evaluation suite.

## Keyword-to-Evidence Matrix

| Skill / Keyword | Implementation File | Feature | Verification / Test | Measured Result | Status |
|---|---|---|---|---|---|
| React / Vite / Chart.js | `dashboard/src/FinSightAnalyst.jsx` | 10-tab analyst dashboard | `npm run build` | Built in 270ms | Verified |
| PostgreSQL / Star Schema | `analytics/warehouse/schema.sql` | 5 dims, fact table, governance tables, views | `EXPLAIN ANALYZE` (1M rows) | `1,318.6 ms` monthly, `1,460.0 ms` regional | Verified |
| Power BI / DAX / M | `analytics/bi/measures.dax`, `power_query.m` | 16 DAX measures, M scripts, model schema | SQL reconciliation queries | No `.pbix` (no Desktop app) | Partially implemented |
| Excel (`openpyxl`) | `analytics/export_excel.py` | 8-sheet executive workbook | `validate_workbook()` | 7 tables, 3 charts, 43 formulas | Verified |
| AI / RAG / Safety | `analytics/assistant.py` | Grounded retrieval, injection blocking | `evaluate_assistant.py` | `108/112` (`96.43%`), `12/12` blocked | Verified |
