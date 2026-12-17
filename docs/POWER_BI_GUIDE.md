# Power BI Financial Intelligence Source Pack

Power BI Desktop is installed in the current environment, but a native report has not yet been saved or validated. The existing Power BI files are source artifacts and specifications; they are not a completed `.pbix` report.

Start with [`powerbi/README.md`](powerbi/README.md) for the import workbook, reproducible PostgreSQL export command, seven-page layout specification, relationship setup, and Desktop validation steps.

Additional artifacts:

- [`analytics/powerbi/export_powerbi.py`](../analytics/powerbi/export_powerbi.py) — read-only export of warehouse and ML evaluation data.
- [`analytics/bi/measures.dax`](../analytics/bi/measures.dax) — explicit DAX measure definitions.
- [`analytics/bi/power_query.m`](../analytics/bi/power_query.m) — parameterized PostgreSQL Power Query source.
- [`analytics/bi/model_schema.json`](../analytics/bi/model_schema.json) — seven-page design and semantic-model specification.
- [`powerbi/DATA_MODEL.md`](powerbi/DATA_MODEL.md) — relationships, table grain, and filter behavior.
- [`powerbi/VALIDATION_RESULTS.md`](powerbi/VALIDATION_RESULTS.md) — independently verified warehouse totals and remaining Desktop validation.

The report remains incomplete until its visuals and semantic model are authored, saved, reopened, refreshed, and checked in Power BI Desktop.
