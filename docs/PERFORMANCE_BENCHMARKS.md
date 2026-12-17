# Performance Benchmarks (1,000,000 Synthetic Transactions)

Executed locally against PostgreSQL 16 (`postgres:16-alpine` in Docker, `127.0.0.1:54329/finsight_test`).

## Generation & ETL Ingestion

- **Synthetic Dataset Generation (`python -m analytics.generate --size large`)**:
  - 25,000 customers, 40,000 accounts, 1,000,000 transactions -> **4.46 seconds**
- **PostgreSQL ETL Pipeline (`python -m analytics.pipeline`)**:
  - `accepted: 1,000,000`, `rejected: 0`, `reconciliation: MATCHED`
  - Fact `COPY` + upsert + reconciliation duration: **22,618 ms** (total CLI run including 65,000 dimension upserts: **97.85 seconds**)

## `EXPLAIN ANALYZE` Query Benchmarks (1M Rows)

- `SELECT * FROM analytics.monthly_activity ORDER BY month` -> **1,318.6 ms** (36 monthly rows aggregated from 1,000,000 fact rows)
- `SELECT * FROM analytics.regional_exposure ORDER BY value DESC` -> **1,460.0 ms** (4 provincial rows using `fact_transactions_account_idx`)
