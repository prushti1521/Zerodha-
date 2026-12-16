# Architecture Overview

FinSight AI separates operational demo trading from synthetic analytical warehousing, machine learning, BI reporting, and AI-assisted retrieval.

```mermaid
flowchart LR
    UI["React + Vite (frontend :3000, dashboard :3001)"] -->|Session Cookie| EXP["Express Backend (:3002)"]
    EXP -->|Row-Locked SQL| TDB[("PostgreSQL Trading DB")]
    EXP -->|"/api/analytics/* + X-Analytics-Key"| FAPI["FastAPI Analytics (:8000)"]
    FAPI -->|"SET TRANSACTION READ ONLY"| ADB[("PostgreSQL Analytics Schema")]
    ETL["Python ETL (CSV/JSON/Parquet)"] -->|"COPY + Upsert + Quarantine"| ADB
    ADB --> BI["Power BI Model & Excel Workbooks"]
    ADB --> ML["Scikit-Learn / SciPy ML Suites"]
```

## Key Architectural Principles

1. **Operational Isolation**: Trading operations (`users`, `holdings`, `orders`, `demo_funds`) are isolated from synthetic analytics (`analytics.*` schema).
2. **Zero Client-Side Secrets**: The React dashboard authenticates via Express session cookies; Express injects `X-Analytics-Key` server-side.
3. **Graceful Degradation**: The trading dashboard remains fully operational even if the FastAPI analytics service is offline.
