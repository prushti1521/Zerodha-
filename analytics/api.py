import json
import os
import secrets
import time
from collections import defaultdict, deque
from pathlib import Path

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

app = FastAPI(title="FinSight synthetic analytics")

_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
RATE_LIMIT_MAX = int(os.getenv("ANALYTICS_RATE_LIMIT", "120"))
RATE_LIMIT_WINDOW = 60.0


def authorize(request: Request, x_analytics_key: str = Header(default="")):
    key = os.environ.get("ANALYTICS_API_KEY", "")
    if not key or not secrets.compare_digest(key, x_analytics_key):
        raise HTTPException(401, "Unauthorized")
    client_id = request.client.host if request.client else "local"
    now = time.monotonic()
    bucket = _RATE_BUCKETS[client_id]
    while bucket and now - bucket[0] > RATE_LIMIT_WINDOW:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX:
        raise HTTPException(429, "Rate limit exceeded; retry shortly.")
    bucket.append(now)


QUERIES = {
    "monthly": "SELECT * FROM analytics.monthly_activity ORDER BY month",
    "growth": (
        "WITH monthly AS ("
        "SELECT month, transaction_count, transaction_value, active_accounts, synthetic_fraud_count, "
        "lag(transaction_value) OVER (ORDER BY month) AS previous_value "
        "FROM analytics.monthly_activity) "
        "SELECT month, transaction_count, round(transaction_value, 2) AS transaction_value, "
        "round(previous_value, 2) AS previous_value, "
        "round(100.0 * (transaction_value - previous_value) / NULLIF(previous_value, 0), 2) AS growth_pct, "
        "active_accounts, synthetic_fraud_count FROM monthly ORDER BY month"
    ),
    "quality": (
        "SELECT r.run_id, r.completed_at, r.accepted, r.rejected, r.duplicates_skipped, "
        "r.source_format, r.duration_ms, r.status, rec.status AS reconciliation_status "
        "FROM analytics.pipeline_runs r "
        "LEFT JOIN analytics.reconciliation_log rec USING (run_id) "
        "ORDER BY r.run_id DESC LIMIT 30"
    ),
    "regions": "SELECT * FROM analytics.regional_exposure ORDER BY value DESC",
    "channels": (
        "SELECT ch.channel_code AS channel, ch.channel_name, ch.channel_group, "
        "count(t.transaction_id) AS transactions, "
        "round(coalesce(sum(t.amount_cents), 0) / 100.0, 2) AS value, "
        "count(*) FILTER (WHERE t.synthetic_fraud) AS fraud_count, "
        "round(100.0 * count(*) FILTER (WHERE t.synthetic_fraud) / NULLIF(count(t.transaction_id), 0), 3) AS fraud_rate_pct "
        "FROM analytics.dim_channel ch "
        "LEFT JOIN analytics.fact_transactions t ON t.channel = ch.channel_code "
        "GROUP BY ch.channel_code, ch.channel_name, ch.channel_group ORDER BY value DESC"
    ),
    "fraud": (
        "SELECT date_trunc('month', day::timestamp)::date AS month, channel, "
        "count(*) AS total_transactions, "
        "count(*) FILTER (WHERE synthetic_fraud) AS fraud_count, "
        "round(100.0 * count(*) FILTER (WHERE synthetic_fraud) / NULLIF(count(*), 0), 3) AS fraud_rate_pct, "
        "round(coalesce(sum(amount_cents) FILTER (WHERE synthetic_fraud), 0) / 100.0, 2) AS fraud_value_cad "
        "FROM analytics.fact_transactions GROUP BY 1, 2 ORDER BY 1, 2"
    ),
    "cohorts": (
        "SELECT cohort_month, activity_month, months_since_cohort, active_customers, cohort_value_cad "
        "FROM analytics.customer_cohorts WHERE months_since_cohort <= 6 "
        "ORDER BY cohort_month, months_since_cohort LIMIT 120"
    ),
    "freshness": "SELECT * FROM analytics.data_freshness",
    "lineage": (
        "SELECT lineage_id, run_id, source_path, source_format, left(file_sha256, 12) AS file_sha256_prefix, "
        "target_table, records_read, records_loaded, records_quarantined, recorded_at "
        "FROM analytics.data_lineage ORDER BY lineage_id DESC LIMIT 20"
    ),
    "profiles": (
        "SELECT profile_id, run_id, table_name, row_count, null_count, duplicate_count, "
        "min_amount_cents, max_amount_cents, avg_amount_cents, min_date, max_date, profiled_at "
        "FROM analytics.data_profiles ORDER BY profile_id DESC LIMIT 20"
    ),
    "quarantine": (
        "SELECT run_id, row_number, reason, raw_payload "
        "FROM analytics.quarantine ORDER BY run_id DESC, row_number ASC LIMIT 50"
    ),
    "summary": (
        "SELECT count(*) AS transactions, "
        "round(coalesce(sum(amount_cents), 0) / 100.0, 2) AS value, "
        "round(coalesce(avg(amount_cents), 0) / 100.0, 2) AS avg_ticket_cad, "
        "count(DISTINCT account_id) AS active_accounts, "
        "count(*) FILTER (WHERE synthetic_fraud) AS synthetic_fraud_count, "
        "round(100.0 * count(*) FILTER (WHERE synthetic_fraud) / NULLIF(count(*), 0), 3) AS fraud_rate_pct "
        "FROM analytics.fact_transactions"
    ),
}


def query(name: str):
    if name not in QUERIES:
        raise KeyError(f"Unknown metric: {name}")
    with psycopg.connect(os.environ["ANALYTICS_DATABASE_URL"], row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '5s'")
            cur.execute(QUERIES[name])
            return cur.fetchall()


@app.get("/metrics/{name}", dependencies=[Depends(authorize)])
def metrics(name: str):
    if name not in QUERIES:
        raise HTTPException(404, "Unknown metric")
    return {"synthetic": True, "metric": name, "rows": query(name)}


@app.get("/ml/summary", dependencies=[Depends(authorize)])
def ml_summary():
    eval_path = Path("data/processed/evaluation.json")
    if eval_path.exists():
        return {"synthetic": True, "source": "evaluation_cache", "results": json.loads(eval_path.read_text(encoding="utf-8"))}
    source = Path("data/synthetic/transactions.csv")
    if not source.exists():
        raise HTTPException(404, "No synthetic dataset or evaluation cache found.")
    from analytics.run_evaluation import run
    return {"synthetic": True, "source": "computed", "results": run()}


@app.get("/reports/list", dependencies=[Depends(authorize)])
def list_reports():
    out = Path("data/processed")
    files = sorted(p.name for p in out.glob("*.xlsx")) if out.exists() else []
    return {"synthetic": True, "reports": files}


@app.post("/reports/generate", dependencies=[Depends(authorize)])
def generate_reports():
    from analytics.export_excel import export
    generated = export("data/processed")
    return {"synthetic": True, "generated": generated}


@app.get("/reports/download/{filename}", dependencies=[Depends(authorize)])
def download_report(filename: str):
    safe_name = Path(filename).name
    if not safe_name.endswith(".xlsx") or safe_name != filename:
        raise HTTPException(400, "Invalid report filename")
    target = Path("data/processed") / safe_name
    if not target.exists():
        raise HTTPException(404, "Report not found")
    return FileResponse(target, filename=safe_name, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.get("/health")
def health():
    return {"status": "ok"}


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class AlertReview(BaseModel):
    status: str = Field(pattern="^(PENDING|REVIEWED|ESCALATED|DISMISSED)$")
    reviewer: str = Field(default="analyst", min_length=1, max_length=80)
    notes: str = Field(default="", max_length=500)


@app.get("/fraud/alerts", dependencies=[Depends(authorize)])
def fraud_alerts(limit: int = 25):
    safe_limit = max(1, min(100, limit))
    with psycopg.connect(os.environ["ANALYTICS_DATABASE_URL"], row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '5s'")
            cur.execute(
                """
                SELECT t.transaction_id, t.account_id, t.day, round(t.amount_cents / 100.0, 2) AS amount_cad,
                       t.channel, c.region, coalesce(r.status, 'PENDING') AS review_status,
                       coalesce(r.reviewer, '') AS reviewer, coalesce(r.notes, '') AS notes, r.reviewed_at
                FROM analytics.fact_transactions t
                JOIN analytics.dim_account a USING (account_id)
                JOIN analytics.dim_customer c USING (customer_id)
                LEFT JOIN analytics.fraud_alert_reviews r USING (transaction_id)
                WHERE t.synthetic_fraud = true
                ORDER BY t.amount_cents DESC, t.transaction_id DESC
                LIMIT %s
                """,
                (safe_limit,),
            )
            return {"synthetic": True, "alerts": cur.fetchall()}


@app.post("/fraud/alerts/{transaction_id}/review", dependencies=[Depends(authorize)])
def review_fraud_alert(transaction_id: int, body: AlertReview):
    with psycopg.connect(os.environ["ANALYTICS_DATABASE_URL"], row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO analytics.fraud_alert_reviews(transaction_id, status, reviewer, notes, reviewed_at)
                VALUES (%s, %s, %s, %s, now())
                ON CONFLICT(transaction_id) DO UPDATE SET
                    status = excluded.status,
                    reviewer = excluded.reviewer,
                    notes = excluded.notes,
                    reviewed_at = now()
                RETURNING transaction_id, status, reviewer, notes, reviewed_at
                """,
                (transaction_id, body.status, body.reviewer, body.notes),
            )
            row = cur.fetchone()
            return {"synthetic": True, "review": row}


@app.get("/analytics/statistics", dependencies=[Depends(authorize)])
def analytics_statistics():
    source = Path("data/synthetic/transactions.csv")
    if not source.exists():
        raise HTTPException(404, "Synthetic CSV dataset not generated")
    from analytics.stats import evaluate_statistics
    return evaluate_statistics(str(source))


@app.post("/ask", dependencies=[Depends(authorize)])
def ask(body: Question):
    from analytics.assistant import answer
    return answer(body.question)


@app.get("/")
def portal():
    return FileResponse(Path(__file__).parent / "portal/index.html")
