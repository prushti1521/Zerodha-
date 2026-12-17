# Semantic model specification

The model uses imported tables from `FinSight_AI_Analytics_Source.xlsx`. The warehouse fact and five dimensions form the operational star schema; pipeline/governance and machine-learning evaluation tables are independent reporting tables.

## Operational relationships

| One side | Many side | Cardinality | Filter direction |
|---|---|---|---|
| `DimRegion[region_code]` | `DimCustomer[region]` | 1:* | Single |
| `DimCustomer[customer_id]` | `DimAccount[customer_id]` | 1:* | Single |
| `DimAccount[account_id]` | `FactTransactions[account_id]` | 1:* | Single |
| `DimDate[day]` | `FactTransactions[day]` | 1:* | Single |
| `DimChannel[channel_code]` | `FactTransactions[channel]` | 1:* | Single |

These are the five relationships in `analytics/bi/model_schema.json`. They preserve unique dimension keys and a single filter path from each dimension to transaction facts. Do not add a direct `DimRegion`-to-fact relationship or a second customer-to-fact path. Pipeline tables are not linked to transactions because the fact schema has no verified pipeline-run key.

## Disconnected reporting tables

- `PipelineRuns`, `Reconciliation`, `QuarantineReasons`, `FraudReviews`, `DataLineage`, `DataFreshness`, and `SchemaVersions` describe ingestion and governance. Connect them only if a verified key and intended grain are available.
- `AI_Benchmark` contains aggregate analyst-evaluation counts and rates.
- `ModelEvaluation` contains long-form metrics from the checked-in evaluation artifact. A metric row is included only when that model actually produced it; `None` metrics such as Isolation Forest Brier score are omitted.
- `BenchmarkSummary` contains a separate, static summary of the verified `finsight_benchmark` execution. It is not related to `FactTransactions`.

## Date and currency conventions

`DimDate[day]` is the unique date key and should be marked as the date table. The extract adds `month_start` and `year_month_sort` derived from the warehouse date attributes to support chronological monthly visuals. Sort `month_name` by `month` only for within-year use; use `month_start` or `year_month_sort` for a continuous multi-year axis.

`FactTransactions[amount_cents]` is an integer CAD cent amount. Measures divide cents by 100. The database enforces `currency = 'CAD'`; no foreign-exchange conversion is applied. Gross transaction value is not company revenue.

## Filter behavior

Date, region, account, and channel dimensions filter transaction facts in one direction. `Active Customers` applies the set of fact-side active account IDs back to `DimAccount` with `TREATAS`, so it respects the current report context without introducing a bidirectional relationship. Pipeline, evaluation, and benchmark figures remain independent of operational slicers.

## Grain

- `FactTransactions`: one row per warehouse transaction.
- `DimCustomer`: one row per customer.
- `DimAccount`: one row per account.
- `DimRegion`: one row per province/territory code in the synthetic dataset.
- `DimChannel`: one row per channel code.
- `DimDate`: one row per calendar day.
- `PipelineRuns`: one row per ETL run.
- `Reconciliation`: one row per recorded source-to-warehouse check.
- `QuarantineReasons`: one row per run and rejection reason, aggregated by the exporter.
- `FraudReviews`: one row per reviewed transaction, when present.
- `DataLineage`: one row per lineage record; path and hash are intentionally excluded.
- `DataFreshness`: one warehouse-level snapshot row.
- `SchemaVersions`: one row per schema version.
- `AI_Benchmark`: one aggregate benchmark row.
- `ModelEvaluation`: one row per available model/metric pair.
- `BenchmarkSummary`: one row per isolated benchmark metric.

The report/model described here remains a specification until loaded and validated in Power BI Desktop.
