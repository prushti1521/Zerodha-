# Power BI source artifacts

The current source pack and precise Desktop status are documented in [`docs/powerbi/README.md`](../../docs/powerbi/README.md).

- `measures.dax` contains explicit measures for the portable workbook's PascalCase table names.
- `power_query.m` provides parameterized PostgreSQL queries; rename the imported queries to the PascalCase table names in the model specification before applying the DAX. Credentials must be supplied through Power BI's data-source settings.
- `model_schema.json` records the five intended one-to-many operational relationships and seven-page design specification. It does not assert that these objects exist in a saved report.
- `validation_queries.sql` contains read-only SQL checks against the warehouse.

Generate or refresh the sanitized workbook from the read-only warehouse exporter:

```powershell
.\.venv\Scripts\python.exe analytics\powerbi\export_powerbi.py
```

No `.pbix`, `.pbip`, or rendered report has been created or validated yet.
