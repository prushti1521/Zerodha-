# FinSight AI — Financial Intelligence & Trading Platform

A unified full-stack portfolio platform combining a **demo brokerage trading application** (React + Express + PostgreSQL) with **FinSight AI**, an isolated **financial data engineering, warehouse analytics, machine learning, BI reporting, and grounded AI analyst** platform operating strictly on synthetic Canadian banking data.

> **Disclaimer**: All trading balances/orders are simulated demo records, and all FinSight AI datasets are 100% synthetic. No real brokerage execution, payments, or customer PII are used.

## Architecture

```text
frontend/    Public React + Vite marketing & auth site (port 3000)
dashboard/   Protected React + Vite trading dashboard + FinSight AI Analyst UI (port 3001)
backend/     Express 4 API, PostgreSQL session auth, atomic BUY/SELL ledger, /api/analytics proxy (port 3002)
analytics/   Python FastAPI analytics service, ETL (CSV/JSON/Parquet), PostgreSQL star schema, ML, Excel & Power BI
docs/        Implementation report, security audit, data dictionary, ML/AI/BI & benchmark docs
```

## Technology Stack

- **Frontend**: React 19, React Router DOM 7, Vite 8, Chart.js 4 (`react-chartjs-2`), Axios
- **Trading Backend**: Node.js 22, Express 4, `pg`, `bcryptjs`, `express-session`, `connect-pg-simple`, `cors`
- **Analytics & ML**: Python 3.13, FastAPI, Uvicorn, `psycopg` 3, `pandas`, `pyarrow`, `scikit-learn`, `openpyxl`
- **Database**: PostgreSQL 16 (separate `trading` and `analytics` schemas/databases)
- **BI**: Power BI source pack and warehouse exporter (`analytics/powerbi/export_powerbi.py`, `docs/powerbi/`) & multi-sheet Excel reporting

## Data Pipeline & Warehouse (`analytics/`)

- **Ingestion (`analytics/pipeline.py`)**: Atomic, idempotent ingestion supporting **CSV, JSON, and Parquet** (`--format auto|csv|json|parquet`), `--incremental` checkpointing via SHA-256 file hashes, duplicate detection, invalid-record quarantine, data profiling, data lineage, and source-to-warehouse reconciliation.
- **Star Schema (`analytics/warehouse/schema.sql`)**: `dim_region`, `dim_channel`, `dim_customer`, `dim_account`, `dim_date`, `fact_transactions`, plus governance tables (`pipeline_runs`, `quarantine`, `schema_versions`, `source_checkpoints`, `data_profiles`, `data_lineage`, `reconciliation_log`) and analytical views (`monthly_activity`, `regional_exposure`, `data_freshness`, `customer_cohorts`).

## Machine Learning & AI Analyst

- **Fraud Detection (`analytics/models.py`)**: Chronological 80/20 holdout comparing Majority Baseline, Logistic Regression, Random Forest, and Isolation Forest with validation-slice F1 threshold tuning and PR-AUC / ROC-AUC / Brier score.
- **Customer Analytics (`analytics/customer_models.py`)**: RFM K-Means segmentation with silhouette evaluation and chronological 90-day churn prediction.
- **Forecasting (`analytics/forecast.py`)**: Daily spend forecasting comparing `weekly_naive`, `rolling_mean`, and `ridge_seasonal` on a 90-day holdout.
- **NLP (`analytics/feedback.py`)**: Synthetic template-grouped feedback sentiment classifier (`StratifiedGroupKFold`, TF-IDF + Logistic Regression).
- **Credit Risk (`analytics/credit.py`)**: Strictly educational synthetic logistic simulation.
- **AI Analyst (`analytics/assistant.py`)**: Read-only retrieval over 11 approved warehouse/ML metrics with prompt-injection blocking, ambiguity detection, grounded numerical summaries, and optional OpenAI-compatible summarization (`analytics/llm.py`).

## Power BI financial intelligence

The Power BI source pack exports the operational PostgreSQL analytics warehouse and existing evaluation artifacts into a sanitized, portable Import-mode workbook. It includes the verified 2,000-transaction demo, dimensional tables, governance data, AI/ML evaluation metrics, and a separately scoped one-million-row benchmark summary.

- [Power BI source pack and setup status](docs/powerbi/README.md)
- [Portable source workbook](docs/powerbi/FinSight_AI_Analytics_Source.xlsx)
- [Power BI theme](docs/powerbi/FinSight_Theme.json)
- [Semantic model and relationships](docs/powerbi/DATA_MODEL.md)
- [DAX measure catalog](docs/powerbi/DAX_MEASURES.md) and [copy-ready DAX](analytics/bi/measures.dax)
- [Data dictionary](docs/powerbi/DATA_DICTIONARY.md)
- [Evidence and current validation limits](docs/powerbi/VALIDATION_RESULTS.md)

Refresh the workbook from the actual warehouse with:

```powershell
.\.venv\Scripts\python.exe analytics\powerbi\export_powerbi.py
```

Verified operational demo results are 2,000 transactions, CA$551,028.14 value, CA$275.51 average transaction, 160 transacting accounts, and 22 synthetic fraud flags (1.10%). Monthly, regional, and channel totals each reconcile to the warehouse with CA$0.00 discrepancy. All figures are synthetic and educational.

**Native report status:** Power BI Desktop is installed, but a `.pbix`, `.pbip`, seven-page report, and rendered screenshots have not yet been created or validated. The source pack is ready for Desktop authoring; see the setup guide for the remaining Desktop steps.

## Security Measures

- Session-authenticated Express proxy (`/api/analytics/*` behind `requireAuth`) injects `X-Analytics-Key` server-side so privileged analytics keys are never embedded in client builds.
- PostgreSQL analytics queries run inside `SET TRANSACTION READ ONLY` with `SET LOCAL statement_timeout = '5s'`.
- Trading `BUY`/`SELL` operations execute inside serializable row-locked transactions (`SELECT ... FOR UPDATE`) with `Idempotency-Key` support.

## Reproducible Setup

1. **PostgreSQL**: Create databases `zerodha` (trading) and `finsight` (analytics).
2. **Backend**:
   ```powershell
   cd backend
   Copy-Item .env.example .env
   npm ci
   npm run start:prod
   ```
3. **Analytics API & ETL**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install -r analytics/requirements-ml.txt
   $env:ANALYTICS_DATABASE_URL="postgresql://finsight:<pw>@127.0.0.1:5432/finsight"
   $env:ANALYTICS_API_KEY="local-dev-key"
   .\.venv\Scripts\python -m analytics.generate --size small
   .\.venv\Scripts\python -m analytics.pipeline
   .\.venv\Scripts\python -m uvicorn analytics.api:app --host 127.0.0.1 --port 8000
   ```
4. **Dashboard & Frontend**:
   ```powershell
   cd dashboard; npm ci; npm run build; npm run start
   cd ../frontend; npm ci; npm run build; npm run start
   ```

## Documentation

- [Final Implementation Report](docs/FINAL_IMPLEMENTATION_REPORT.md)
- [Security Audit](docs/SECURITY_AUDIT.md)
- [Data Dictionary](docs/DATA_DICTIONARY.md)
- [Power BI Guide](docs/POWER_BI_GUIDE.md)
- [Excel Reporting](docs/EXCEL_REPORTING.md)
- [ML Evaluation](docs/ML_EVALUATION.md)
- [AI Evaluation](docs/AI_EVALUATION.md)
- [Performance Benchmarks](docs/PERFORMANCE_BENCHMARKS.md)
- [Resume Evidence](docs/RESUME_EVIDENCE.md)

## Limitations

- All FinSight datasets and ML evaluations are synthetic; models are not calibrated for production fraud or lending decisions.
- A native `.pbix`/`.pbip` has not yet been created or validated; Power BI DAX, M scripts, source workbook, model specification, and reconciliation evidence are provided instead.

## Architecture diagram

```mermaid
flowchart LR
  Web[React frontend] --> API[Express API]
  Dashboard[React dashboard] --> API
  API --> Trade[(Trading PostgreSQL)]
  API --> Analytics[FastAPI]
  Sources[CSV / JSON / Parquet] --> ETL[ETL pipeline]
  ETL --> Warehouse[(Analytics warehouse)]
  Analytics --> Warehouse
  Analytics --> ML[ML and AI analyst]
  Warehouse --> BI[Excel and Power BI]
```

Deployment is manual. Historical model metrics are not current runtime guarantees.
