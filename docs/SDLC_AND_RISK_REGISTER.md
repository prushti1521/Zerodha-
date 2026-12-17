# SDLC, Risk Register & Model Cards

## Development Methodology

Built iteratively across two structured phases:
- **Phase 1 (Foundation)**: Trading integrity fixes, synthetic generator, PostgreSQL star schema, CSV ETL, baseline ML & AI assistant.
- **Phase 2 (Enterprise Hardening)**: Repository cleanup, multi-format ETL (CSV/JSON/Parquet), session-authenticated proxy, 10-tab React dashboard, Power BI/Excel BI, SciPy statistics, fraud alert review workflow, and 1M-row benchmarking.

## Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Client-side API key exposure | High (prior) | High | Replaced with server-side `/api/analytics/*` proxy behind `requireAuth`. |
| Synthetic ML misinterpretation as production risk | Medium | High | Explicit `synthetic: true`, `educational_only: true`, and `limitations` fields in all API/ML outputs. |
