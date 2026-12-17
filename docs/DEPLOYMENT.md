# Deployment Guide

## Local / Docker Compose

1. Copy `.env.example` to `.env` and set strong secrets.
2. Start PostgreSQL, Express, and FastAPI:
   ```powershell
   docker compose up -d --build
   ```
3. Seed the synthetic warehouse:
   ```powershell
   python -m analytics.generate --size small
   python -m analytics.pipeline
   ```
4. Build and serve `dashboard/` and `frontend/` via Vite (`npm run build`).

## Cloud Readiness & Blockers

- **Frontend / Dashboard**: Ready for static hosting (e.g., Vercel) with Vite production builds (`npm run build`).
- **Backend & Analytics API**: Containerized (`analytics/Dockerfile`, `docker-compose.yml`).
- **Blocker**: No live cloud credentials or managed PostgreSQL instance were provisioned in this environment; all verification was performed locally against Dockerized PostgreSQL 16.
