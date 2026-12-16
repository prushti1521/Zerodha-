# SDLC, Risk Register & Model Cards

## Development Methodology

Built iteratively across two structured phases:
- **Phase 1 (Foundation)**: Trading integrity fixes, synthetic generator, PostgreSQL star schema, CSV ETL, baseline ML & AI assistant.
- **Phase 2 (Enterprise Hardening)**: Repository cleanup, multi-format ETL (CSV/JSON/Parquet), session-authenticated proxy, 10-tab React dashboard, Power BI/Excel BI, SciPy statistics, fraud alert review workflow, and 1M-row benchmarking.

## Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Client-side API key exposure | High (prior) | High | Replaced with server-side `/api/analytics/*` proxy behind `requireAuth`. |
| Write-back CI workflows pushing unverified commits | Medium | Medium | Converted `security-remediation.yml` and `vite-migration.yml` to `contents: read`. |
| Synthetic ML misinterpretation as production risk | Medium | High | Explicit `synthetic: true`, `educational_only: true`, and `limitations` fields in all API/ML outputs. |
| Concurrent BUY/SELL race conditions | Medium | High | `SELECT ... FOR UPDATE` row locks + `Idempotency-Key` uniqueness verified by `trading.integration.cjs`. |
