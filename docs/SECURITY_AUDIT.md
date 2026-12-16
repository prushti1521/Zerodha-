# Security Audit

## Dependency Audits

- `backend` (`npm audit --audit-level=high`): **0 vulnerabilities**
- `dashboard` (`npm audit --audit-level=high`): **0 vulnerabilities**
- `frontend` (`npm audit --audit-level=high`): **0 vulnerabilities**
- Python `.venv` (`pip-audit`): **No known vulnerabilities found**

## Secret & Hygiene Audit

- Tracked `.env` files (excluding `.env.example`): **0**
- High-entropy API key / private key regex matches in tracked files: **0**
- `dashboard/node_modules` (50,370 files) and `dashboard/build` (5 files) untracked from Git.
- GitHub Actions `security-remediation.yml` and `vite-migration.yml` restricted from `contents: write` to `contents: read`.

## Application Security Controls

1. **No Client-Embedded Analytics Key**: `backend/server.js` exposes `/api/analytics/*` behind `requireAuth` (PostgreSQL-backed `express-session` cookie) and injects `X-Analytics-Key` server-side.
2. **Read-Only Analytical SQL**: `analytics/api.py` enforces `SET TRANSACTION READ ONLY` and `SET LOCAL statement_timeout = '5s'`, and only executes allowlisted parameterized/static queries in `QUERIES`.
3. **AI Prompt Injection & SQL Defenses**: `analytics/assistant.py` blocks DDL/DML/secret/injection keywords (`drop`, `delete`, `update`, `insert`, `password`, `secret`, `union`, `bypass`, etc.) and never executes user-supplied SQL.
4. **Trading Integrity**: `backend/server.js` uses `SELECT ... FOR UPDATE` row locks, `Idempotency-Key` validation, integer-cent math, and `bcryptjs` (cost 12) password hashing.
