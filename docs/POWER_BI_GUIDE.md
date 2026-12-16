# Power BI Semantic Model & Reporting Guide

> **Status**: Power BI Desktop (`PBIDesktop.exe`) is not installed in this environment, so no `.pbix` binary file was generated. All semantic model artifacts (DAX measures, Power Query M scripts, star-schema relationships, and source-to-KPI validation SQL) are provided and ready for direct import.

## Artifacts

- [`analytics/bi/power_query.m`](../analytics/bi/power_query.m) — Power Query M scripts for `dim_region`, `dim_channel`, `dim_customer`, `dim_account`, `dim_date`, `fact_transactions`, and `pipeline_runs`
- [`analytics/bi/measures.dax`](../analytics/bi/measures.dax) — 16 DAX measures (Transaction Count, Transaction Value CAD, Avg Ticket CAD, Active Accounts, Active Customers, Synthetic Fraud Count/Value/Rate %, Prior Month Value, MoM Growth %, Rolling 7D/30D, Digital Channel Share %, Pipeline Accepted/Rejected/Rejection Rate %)
- [`analytics/bi/model_schema.json`](../analytics/bi/model_schema.json) — Star-schema relationships (`1:*` single-direction) and 6-page report specification
- [`analytics/bi/validation_queries.sql`](../analytics/bi/validation_queries.sql) — SQL queries to reconcile Power BI KPI cards against PostgreSQL

## Steps to Build the `.pbix` in Power BI Desktop

1. Open Power BI Desktop -> **Get Data** -> **PostgreSQL database** (`PgHost`, `PgDatabase`).
2. Load the 7 tables using `analytics/bi/power_query.m` (supply credentials via Data Source Settings).
3. Verify the 5 `1:*` relationships in **Model** view per `analytics/bi/model_schema.json`.
4. Add each measure from `analytics/bi/measures.dax`.
5. Build the 6 report pages and verify totals against `analytics/bi/validation_queries.sql`.
