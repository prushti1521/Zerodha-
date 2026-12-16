import os
import secrets
import psycopg
from fastapi import FastAPI, Header, HTTPException, Depends
from psycopg.rows import dict_row

app=FastAPI(title="FinSight synthetic analytics")
def authorize(x_analytics_key: str = Header(default="")):
    key=os.environ.get("ANALYTICS_API_KEY","")
    if not key or not secrets.compare_digest(key,x_analytics_key):
        raise HTTPException(401,"Unauthorized")

QUERIES={
 "monthly":"SELECT * FROM analytics.monthly_activity ORDER BY month",
 "quality":"SELECT run_id,completed_at,accepted,rejected FROM analytics.pipeline_runs ORDER BY run_id DESC LIMIT 30",
 "regions":"SELECT c.region,count(*) AS transactions,sum(t.amount_cents)/100.0 AS value FROM analytics.fact_transactions t JOIN analytics.dim_account a USING(account_id) JOIN analytics.dim_customer c USING(customer_id) GROUP BY c.region ORDER BY c.region",
 "summary":"SELECT count(*) AS transactions,coalesce(sum(amount_cents),0)/100.0 AS value,count(DISTINCT account_id) AS active_accounts FROM analytics.fact_transactions"
}
def query(name):
    with psycopg.connect(os.environ["ANALYTICS_DATABASE_URL"],row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '5s'")
            cur.execute(QUERIES[name])
            return cur.fetchall()

@app.get("/metrics/{name}",dependencies=[Depends(authorize)])
def metrics(name:str):
    if name not in QUERIES:
        raise HTTPException(404,"Unknown metric")
    return {"synthetic":True,"rows":query(name)}

@app.get("/health")
def health():
    return {"status":"ok"}

from pathlib import Path
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse

class Question(BaseModel):
    question: str = Field(min_length=1,max_length=500)

@app.post("/ask",dependencies=[Depends(authorize)])
def ask(body:Question):
    from analytics.assistant import answer
    return answer(body.question)

@app.get("/")
def portal():
    return FileResponse(Path(__file__).parent/"portal/index.html")
