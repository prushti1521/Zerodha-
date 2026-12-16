# Excel Reporting (`analytics/export_excel.py`)

`python -m analytics.export_excel` generates and automatically validates (`validate_workbook`) seven Excel workbooks in `data/processed/`:

1. **`finsight_executive_workbook.xlsx`** (flagship multi-sheet workbook):
   - **8 Worksheets**: `Executive_Summary`, `Monthly_Activity`, `Regional_Exposure`, `Channel_Mix`, `Fraud_Monitoring`, `Data_Quality`, `Customer_Cohorts`, `Documentation`
   - **7 Styled Excel Tables** (`TableStyleMedium9`)
   - **43 Live Formulas**: Dynamic Average Ticket (`=IFERROR(B5/B4,0)`), Fraud Rate (`=IFERROR(B8/B4,0)`), MoM Growth %, and Cross-Sheet Financial Reconciliation (`=IF(ABS(B13-B5)<1,"MATCHED","MISMATCH")`)
   - **3 Native Charts**: Monthly Value LineChart, Regional Exposure BarChart, Channel Value BarChart
   - **Conditional Formatting**: Color scale on regional fraud rate; warning highlight on fraud > 2.0% and rejected rows > 0
   - **Data Validation**: Dropdown (`Draft,Reviewed,Approved`) on `Documentation!B5`
2. **Domain Workbooks**: `executive.xlsx`, `monthly_activity.xlsx`, `regional_exposure.xlsx`, `data_quality.xlsx`, `fraud_monitor.xlsx`, `customer_activity.xlsx`.

> **Limitation**: `openpyxl` does not author binary PivotTable caches; structured Excel Tables are provided for one-click PivotTable insertion in Excel.
