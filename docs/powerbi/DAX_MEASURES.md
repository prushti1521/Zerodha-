# DAX measure library

The complete copy-ready definitions are in [`analytics/bi/measures.dax`](../../analytics/bi/measures.dax). The model uses imported table names from the portable workbook. Add these as explicit measures rather than relying on implicit visual aggregations.

| Measure | Purpose and filter behavior | Format |
|---|---|---|
| `Total Transactions` | Counts fact rows in current dimension filter context. | `#,0` |
| `Total Transaction Value CAD` | Sums integer cents and converts to CAD. Not company revenue. | `$#,##0.00` |
| `Average Transaction Value` | Value divided by transaction count; zero when empty. | `$#,##0.00` |
| `Total Customers` | Counts all customer dimension rows in context. | `#,0` |
| `Active Customers` | Counts customers with fact-side accounts in the current context using `TREATAS`. | `#,0` |
| `Active Accounts` | Distinct accounts with transactions in the current context. | `#,0` |
| `Active Accounts (Master)` | Counts master account rows whose source status is `ACTIVE`. | `#,0` |
| `Synthetic Fraud Count` | Fact rows flagged by the synthetic fraud label. | `#,0` |
| `Synthetic Fraud Rate` | Synthetic fraud count divided by transaction count. | `0.00%` |
| `Synthetic Fraud Value CAD` | CAD value of synthetic fraud-flagged transactions. | `$#,##0.00` |
| `Fraud Value Percentage` | Fraud-flagged value divided by total value. | `0.00%` |
| `Non-Fraud Transaction Count` | Fact rows where the synthetic label is false. | `#,0` |
| `Transactions per Customer` | Transaction count per active customer in current context. | `#,##0.00` |
| `Transaction Value per Customer CAD` | Transaction value per active customer; not revenue. | `$#,##0.00` |
| `Previous Month Transaction Value CAD` | Uses `DATEADD` on the marked date table. | `$#,##0.00` |
| `Month-over-Month Growth` | Current versus previous month value; blank for a zero/missing prior period. | `0.00%;-0.00%;-` |
| `Previous Quarter Transaction Value CAD` | Uses `DATEADD` for the preceding quarter. | `$#,##0.00` |
| `Quarter-over-Quarter Growth` | Current versus previous quarter value; blank for zero/missing prior period. | `0.00%;-0.00%;-` |
| `Previous Year Transaction Value CAD` | Uses `DATEADD` for the prior year. | `$#,##0.00` |
| `Year-over-Year Growth` | Current versus prior year value; blank for zero/missing prior period. | `0.00%;-0.00%;-` |
| `Year-to-Date Transaction Value CAD` | `TOTALYTD` over the marked date table. | `$#,##0.00` |
| `Running Transaction Value CAD` | Running sum over selected dates, retaining slicers. | `$#,##0.00` |
| `Regional Contribution Percentage` | Contribution within current selections after removing only region filtering. | `0.00%` |
| `Channel Contribution Percentage` | Contribution within current selections after removing only channel filtering. | `0.00%` |
| `Total Pipeline Runs` | Counts run rows in the pipeline table. | `#,0` |
| `Successful Pipeline Runs` | Counts rows with source status `SUCCESS`. | `#,0` |
| `Pipeline Success Rate` | Successful runs divided by all runs. | `0.00%` |
| `Accepted Records` | Sum of source accepted-record counters. | `#,0` |
| `Rejected Records` | Sum of rejected-record counters. | `#,0` |
| `Duplicate Records` | Sum of duplicates-skipped counters. | `#,0` |
| `Data Acceptance Rate` | Accepted divided by accepted plus rejected; zero when denominator is zero. | `0.00%` |
| `Financial Reconciliation Difference CAD` | Latest recorded source total minus warehouse total, in CAD. | `$#,##0.00;-$#,##0.00;$0.00` |
| `Financial Reconciliation Status` | Returns `NO DATA`, `MATCHED`, or `MISMATCH` using the latest difference. | Text |
| `Latest Pipeline Run` | Latest completion timestamp. | `yyyy-mm-dd hh:mm` |
| `Data Freshness Hours` | Nonnegative elapsed hours since the latest run; blank if no run exists. | `#,##0.0` |
| `AI Benchmark Pass Rate` | Existing aggregate AI Analyst benchmark rate; does not imply universal accuracy. | `0.00%` |

`REMOVEFILTERS` in regional/channel contribution keeps date and other slicer context. `ALLSELECTED` in the running total respects the selected date range. Pipeline and model-evaluation tables are disconnected from transaction facts and therefore do not respond to operational slicers. Validate time-intelligence behavior against a contiguous marked `DimDate` before publishing.
