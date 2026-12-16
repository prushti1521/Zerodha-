# Test Results

All tests below were executed against disposable PostgreSQL 16 databases (`finsight_test` and `trading_test`) on `127.0.0.1:54329`.

| Suite | Command | Result | Scope |
|---|---|---|---|
| Analytics Unit & Integration | `python -m unittest discover -s analytics/tests -v` | **12 passed, 0 failed** (2.978s) | Assistant routing/grounding/blocking, CSV/JSON/Parquet ETL, quarantine, incremental skip, ML baselines, FastAPI endpoints, Excel export validation |
| Trading Backend Integrity | `node backend/trading.integration.cjs` | **Passed** | Concurrent BUY/SELL replay, oversell prevention, cash reconciliation |
| Express -> FastAPI E2E Proxy | `httpx` session test against `:3002/api/analytics/*` | **Passed** | 401 unauthenticated rejection, session signup/login, 1,000,000-row summary & `/ask` grounded response |
| React Production Builds | `npm run build` in `dashboard/` and `frontend/` | **Passed** (270ms / 330ms) | Vite 8 production bundles |
| AI Analyst 112-Question Eval | `python -m analytics.evaluate_assistant` | **108/112 (96.43%)** | 79/82 supported, 12/12 blocked, 17/18 ambiguous |
| Browser E2E (Playwright) | `npx playwright test analytics/tests/browser.spec.js` | **Not run locally** | Updated for new UI; configured in `.github/workflows/finsight-verification.yml` |
