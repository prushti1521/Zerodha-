# Data Governance & Quality Framework

- **Classification**: All FinSight analytical records are strictly synthetic; no real customer PII is collected or stored.
- **Data Lineage**: Every ETL run records `source_path`, `source_format`, and `file_sha256` in `analytics.data_lineage`.
- **Schema Versioning**: Applied schema migrations are tracked in `analytics.schema_versions` (`1.0.0`, `2.0.0`).
- **Automated Quality Gates**:
  - Business rule checks (`amount_cents > 0`, `currency = 'CAD'`, valid `channel` & `region`, valid `account_id` FK).
  - Invalid rows are isolated in `analytics.quarantine` with `raw_payload` and `reason`.
  - Source-to-warehouse row count & cent-level sum checks are recorded in `analytics.reconciliation_log`.
- **Access Control**: FastAPI enforces `X-Analytics-Key`, rate limiting, and `SET TRANSACTION READ ONLY` with `5s` statement timeout.
