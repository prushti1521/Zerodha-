# Data Dictionary (`analytics` schema v2.0.0)

## Dimension & Reference Tables

- **`analytics.dim_region`**: `region_code` (`ON`, `BC`, `QC`, `AB`), `region_name`, `country` (`CA`), `timezone`.
- **`analytics.dim_channel`**: `channel_code` (`WEB`, `MOBILE`, `BRANCH`), `channel_name`, `channel_group` (`Digital`/`Physical`), `is_digital`.
- **`analytics.dim_customer`**: `customer_id` (PK), `region` (FK `ON`/`BC`/`QC`/`AB`), `segment`, `risk_tier`.
- **`analytics.dim_account`**: `account_id` (PK), `customer_id` (FK -> `dim_customer`), `account_type`, `status`.
- **`analytics.dim_date`**: `day` (PK), `year`, `quarter`, `month`, `month_name`, `day_of_week`, `is_weekend`.

## Fact Table

- **`analytics.fact_transactions`**: `transaction_id` (PK), `account_id` (FK -> `dim_account`), `day` (FK -> `dim_date`), `amount_cents` (`> 0`), `currency` (`CAD`), `channel` (`WEB`/`BRANCH`/`MOBILE`), `synthetic_fraud` (boolean), `source_format`, `batch_id`, `ingested_at`.

## Governance & Monitoring Tables

- **`analytics.pipeline_runs`**: `run_id` (PK), `completed_at`, `accepted`, `rejected`, `source_format`, `source_file`, `schema_version`, `duration_ms`, `status`, `incremental`, `duplicates_skipped`.
- **`analytics.quarantine`**: `(run_id, row_number)` PK, `reason`, `raw_payload`.
- **`analytics.schema_versions`**: `version_id`, `schema_version`, `applied_at`, `description`.
- **`analytics.source_checkpoints`**: `source_name` (PK), `source_format`, `last_file_hash`, `last_max_transaction_id`, `last_max_date`, `row_count`, `updated_at`.
- **`analytics.data_profiles`**: `profile_id`, `run_id`, `table_name`, `row_count`, `null_count`, `duplicate_count`, `min_amount_cents`, `max_amount_cents`, `avg_amount_cents`, `min_date`, `max_date`.
- **`analytics.data_lineage`**: `lineage_id`, `run_id`, `source_path`, `source_format`, `file_sha256`, `target_table`, `records_read`, `records_loaded`, `records_quarantined`.
- **`analytics.reconciliation_log`**: `reconciliation_id`, `run_id`, `source_total_cents`, `warehouse_total_cents`, `source_row_count`, `warehouse_row_count`, `status` (`MATCHED`/`MISMATCH`).
