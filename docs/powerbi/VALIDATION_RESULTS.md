# Validation results

## Verified before Power BI authoring

The live operational warehouse was queried read-only through the running `finsight-live-pg` container. The independent KPI query returned:

| Metric | Verified result |
|---|---:|
| Operational demo transactions | 2,000 |
| Operational transaction value | CA$551,028.14 |
| Average transaction value | CA$275.51 |
| Distinct transacting accounts | 160 |
| Synthetic fraud transactions | 22 |
| Synthetic fraud rate | 1.100% |
| Source-to-warehouse reconciliation | MATCHED |
| Source/warehouse count difference | 0 rows |
| Source/warehouse value difference | CA$0.00 |
| Monthly reconciliation difference | CA$0.00 |
| Regional reconciliation difference | CA$0.00 |
| Channel reconciliation difference | CA$0.00 |

The generated import workbook contains 16 sheets and 16 structured tables. Its operational fact table contains 2,000 rows, customer/account dimensions contain 100/160 rows, and its evaluation table contains 50 available metric rows. The exporter checks key uniqueness, foreign-key coverage, row/value reconciliation, and monthly/regional/channel cent totals before returning success. The benchmark summary is a separate table and is not included in operational figures. The source workbook is 146,343 bytes at the time of validation.

The checked-in AI Analyst artifact reports 112/112 total passes: 82/82 supported, 12/12 blocked, and 18/18 ambiguous/unsupported. These are evaluation-dataset counts, not a universal accuracy claim.

## Desktop report status

Power BI Desktop 2.161.732.0 (64-bit, December 2026) is installed and was opened. The report import actions did not produce an import dialog through the available UI automation. Therefore:

- No `.pbix` or `.pbip` file has been generated or opened for validation.
- The seven page layouts and five relationships remain specifications, not verified report objects.
- No DAX measure has been evaluated inside the Power BI semantic model.
- No slicer, cross-filter, drill-through, bookmark, visual-render, or refresh behavior has been tested in Desktop.
- No rendered screenshots are available.

## Required final verification

After loading the source workbook and creating the model in Desktop, verify the six operational KPI cards against the table above; check the three monthly/regional/channel sums; verify that the date, region, and channel slicers affect only the operational model; confirm the latest reconciliation measure; inspect all visuals for errors; refresh the workbook source; then save and reopen the `.pbix` (and `.pbip`, if used). Do not mark the Desktop report as validated until these steps have actually succeeded.
