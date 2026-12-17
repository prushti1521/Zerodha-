# FinSight AI — Large-Scale ETL Benchmark

## Verified Results

Benchmark date: December 16, 2026 (EST)

| Metric | Result |
|---|---:|
| Synthetic transactions | 1,000,000 |
| Customers | 25,000 |
| Accounts | 40,000 |
| Financial volume (CAD) | $284,497,064.12 |
| Accepted records | 1,000,000 |
| Rejected records | 0 |
| Duplicates skipped | 0 |
| Financial discrepancy | $0.00 |
| Reconciliation | MATCHED |
| End-to-end runtime | 53.7124875 seconds |
| Throughput | Approximately 18,618 records/sec |
| Internal pipeline timing | 7.032 seconds |
| Schema version | 2.0.0 |
| Pipeline status | SUCCESS |

## Methodology

- Python synthetic data generator, seed 42.
- CSV ingestion using PostgreSQL COPY.
- Business-rule validation and duplicate detection.
- Dimensional warehouse loading.
- Source-to-warehouse financial reconciliation.
- Independent PostgreSQL row-count and aggregate verification.
- End-to-end execution measured using PowerShell Measure-Command.
- Isolated benchmark database preserved the original 2,000-record demo.

## Limitations

All records and financial values are synthetic.
Results represent one local benchmark execution, not production
banking performance or guaranteed throughput.
Internal pipeline timing excludes some final database operations.
