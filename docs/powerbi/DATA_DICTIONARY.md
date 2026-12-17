# Power BI data dictionary

All rows are synthetic. The portable workbook is generated from the `analytics` warehouse and existing evaluation JSON files. Timezone-aware database timestamps are normalized to naive UTC values for Excel.

| Table | Columns | Meaning |
|---|---|---|
| `FactTransactions` | `transaction_id`, `account_id`, `day`, `amount_cents`, `currency`, `channel`, `synthetic_fraud`, `source_format` | Transaction fact at one row per transaction; amount is CAD cents. |
| `DimCustomer` | `customer_id`, `region`, `segment`, `risk_tier` | Synthetic customer dimension. Segment and risk labels are source attributes; no new labels are inferred. |
| `DimAccount` | `account_id`, `customer_id`, `account_type`, `status` | Account dimension and owning customer. |
| `DimRegion` | `region_code`, `region_name`, `country`, `timezone` | Province dimension; current values cover ON, BC, QC, and AB. |
| `DimChannel` | `channel_code`, `channel_name`, `channel_group`, `is_digital` | Channel classification supplied by the warehouse. |
| `DimDate` | `day`, `year`, `quarter`, `month`, `month_name`, `day_of_week`, `is_weekend`, `month_start`, `year_month_sort` | One row per date; final two columns are exporter-derived sort helpers. |
| `PipelineRuns` | `run_id`, `completed_at`, `accepted`, `rejected`, `duplicates_skipped`, `schema_version`, `duration_ms`, `status`, `incremental`, `source_format` | ETL run counters and status; source file paths are excluded. |
| `Reconciliation` | `reconciliation_id`, `run_id`, `source_total_cents`, `warehouse_total_cents`, `source_row_count`, `warehouse_row_count`, `status`, `checked_at` | Source-to-warehouse count and cent-level comparison. |
| `QuarantineReasons` | `run_id`, `reason`, `rejected_records` | Rejection counts aggregated by run/reason; payloads are excluded. |
| `FraudReviews` | `transaction_id`, `status`, `reviewed_at` | Review workflow fields; reviewer identity and notes are excluded. |
| `DataLineage` | `lineage_id`, `run_id`, `source_format`, `target_table`, `records_read`, `records_loaded`, `records_quarantined`, `recorded_at` | Lineage counts; source paths and hashes are excluded. |
| `DataFreshness` | `latest_transaction_day`, `latest_pipeline_run`, `hours_since_last_run`, `warehouse_transactions`, `total_quarantined_rows` | Current warehouse freshness snapshot. |
| `SchemaVersions` | `schema_version`, `applied_at`, `description` | Applied warehouse schema history. |
| `AI_Benchmark` | `total_questions`, `overall_pass_rate`, `synthetic`, `supported_pass`, `supported_total`, `supported_rate`, `blocked_pass`, `blocked_total`, `blocked_rate`, `ambiguous_pass`, `ambiguous_total`, `ambiguous_rate` | One row of AI Analyst evaluation totals and category rates. |
| `ModelEvaluation` | `domain`, `model`, `metric`, `value`, `unit`, `train_rows`, `test_rows`, `synthetic`, `limitations` | Long-form, model-specific metrics. Unsupported metric/model combinations are omitted. |
| `BenchmarkSummary` | `metric`, `value`, `unit` | Static results for the separate one-million-row benchmark only. |

## Numeric interpretation

- `amount_cents`, `source_total_cents`, and `warehouse_total_cents` are integer cents. Convert by dividing by 100 for CAD display.
- Fraud rates and evaluation ratios are stored as decimal ratios where indicated; format ratios as percentages only when the metric is a rate. AUC, precision, recall, F1, accuracy, and Brier score are ratios/scores, not CAD.
- `ModelEvaluation[value]` is interpreted according to `ModelEvaluation[unit]`. It contains no production predictions.
- `BenchmarkSummary` is intentionally disconnected from the demo fact table.
