# FinSight AI Power BI source pack

This folder contains a reproducible, sanitized Import-mode data workbook and the source documentation for a Power BI report. The authoritative operational source is the PostgreSQL `analytics` warehouse; the workbook is a portable snapshot generated from it, not fabricated sample data.

## Status

- Power BI Desktop 2.161.732.0 (64-bit, December 2026) is installed.
- `FinSight_AI_Analytics_Source.xlsx` was exported from the live operational warehouse and existing evaluation artifacts.
- The seven-page design is specified in [`analytics/bi/model_schema.json`](../../analytics/bi/model_schema.json).
- No `.pbix`, `.pbip`, PBIR report definition, or TMDL semantic model has been saved or validated yet. The available Desktop automation did not open the import flow, so this source pack does not claim a native report was generated.
- No Power BI screenshots are included; screenshots must come from an actual rendered Desktop report.

## Source workbook contents

Run the exporter from the repository root:

```powershell
.\.venv\Scripts\python.exe analytics\powerbi\export_powerbi.py
```

It reads `ANALYTICS_DATABASE_URL` from the process environment or the root `.env`, opens a PostgreSQL read-only transaction, and writes `FinSight_AI_Analytics_Source.xlsx`. It also reads the existing `data/processed/evaluation.json` and `assistant_eval.json`. No database writes are performed.

The workbook contains 16 structured Excel tables: six star-schema tables, seven governance/quality tables, two evaluation tables, and one separately scoped benchmark table. It intentionally excludes raw quarantine payloads, database credentials, reviewer notes, source file paths, and file hashes.

To refresh an existing report, rerun the exporter at the same path and select **Refresh** in Power BI Desktop. For direct PostgreSQL connectivity instead of the portable workbook, use the parameterized queries in [`analytics/bi/power_query.m`](../../analytics/bi/power_query.m) with `PgHost = "127.0.0.1:54329"` and `PgDatabase = "finsight"`; rename the imported queries to the PascalCase names in the model specification. Provide credentials through Power BI's data-source settings, never in M or a committed file.

## Desktop setup

1. In Power BI Desktop, choose **Get data > Excel workbook** and open this folder's `FinSight_AI_Analytics_Source.xlsx`.
2. Select all 16 structured tables. Confirm `FactTransactions[day]` and `DimDate[day]` are dates, numeric measures are numeric, and flags are Boolean.
3. Create the five single-direction, one-to-many relationships in [`DATA_MODEL.md`](DATA_MODEL.md). Do not relate pipeline runs, evaluation results, or the benchmark to operational transaction facts.
4. Mark `DimDate` as the date table using `DimDate[day]`. Sort `DimDate[month_name]` by `DimDate[month]` and use `month_start` or `year_month_sort` for continuous multi-year monthly visuals.
5. Add the measures from [`analytics/bi/measures.dax`](../../analytics/bi/measures.dax). Apply the formats listed in [`DAX_MEASURES.md`](DAX_MEASURES.md).
6. Import [`FinSight_Theme.json`](FinSight_Theme.json), then build the seven pages in the page specification. The theme and page specification are source assets; they are not proof that the report visuals have been built.
7. Independently validate the report against [`VALIDATION_RESULTS.md`](VALIDATION_RESULTS.md), then use **File > Save as** for a `.pbix`. If PBIP is available in this Desktop version, save a Power BI Project as a separate `.pbip` source-controlled artifact.

## Seven-page layout specification

1. **Executive Financial Overview** — CAD value, transaction count, active customers/accounts, average transaction value, synthetic fraud rate, monthly trends, regional/channel mix, MoM growth, reconciliation status, and date/region/channel slicers.
2. **Transaction & Financial Analytics** — monthly/quarterly trends, count versus value, average ticket, amount distribution, running value, and transaction detail.
3. **Regional & Channel Intelligence** — provincial value/count/contribution/fraud rate, channel metrics, digital versus physical comparison, and a region-by-channel matrix.
4. **Fraud & Risk Intelligence** — synthetic fraud volume/rate/value and trends, review status, and model metrics.
5. **Customer & Account Intelligence** — customer/account KPIs, cohorts, RFM clusters and silhouette score, and churn evaluation.
6. **ETL, Data Quality & Governance** — pipeline history, acceptance/rejection, reconciliation, quarantine reasons, schema/lineage, and the isolated benchmark.
7. **AI & Machine Learning Performance** — AI Analyst results, model comparisons, sample sizes, and limitations.

## Data disclosure

All operational and model-evaluation records are synthetic. Fraud detection, churn, credit-risk, and forecast metrics are educational evaluation results, not production performance guarantees or lending recommendations. The one-million-row benchmark is stored in the separate `BenchmarkSummary` table and must never be combined with operational demo totals.
