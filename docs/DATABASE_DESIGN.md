# Database Design

## Operational Trading Schema (`backend/schema.sql` + `backend/migrations/001_holding_integrity.sql`)

- `users`: `id` PK, `name`, `email` UNIQUE, `password_hash`
- `demo_funds`: `user_id` PK/FK, `balance` (`numeric(14,2)`)
- `demo_fund_transactions`: ledger of `ADD`, `WITHDRAW`, `BUY`, `SELL`
- `holdings`: unique per `(user_id, name)` enforced via migration
- `orders`: `idempotency_key` unique per `(user_id, idempotency_key)`

## Analytical Star Schema (`analytics/warehouse/schema.sql`)

- **Fact Table**: `analytics.fact_transactions` (grain: 1 row per synthetic transaction)
- **Dimensions**: `dim_region`, `dim_channel`, `dim_customer`, `dim_account`, `dim_date`
- **Governance & Monitoring**: `pipeline_runs`, `quarantine`, `schema_versions`, `source_checkpoints`, `data_profiles`, `data_lineage`, `reconciliation_log`, `fraud_alert_reviews`
- **Views**: `monthly_activity`, `regional_exposure`, `data_freshness`, `customer_cohorts`
