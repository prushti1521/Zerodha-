"""Load synthetic CSV data into PostgreSQL atomically. Use an isolated analytics database."""
import argparse
import csv
import os
from pathlib import Path
from datetime import date
import psycopg

def read(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)

def validate(row, accounts):
    tid=int(row["transaction_id"])
    aid=int(row["account_id"])
    day=date.fromisoformat(row["date"])
    cents=int(row["amount_cents"])
    currency=row["currency"]
    channel=row["channel"]
    fraud=row["synthetic_fraud"]
    if tid<=0 or aid not in accounts or cents<=0 or currency!="CAD" or channel not in {"WEB","BRANCH","MOBILE"} or fraud not in {"0","1"}:
        raise ValueError("Business rule violation")
    return tid,aid,day,cents,currency,channel,fraud=="1"

def load(folder, dsn):
    folder=Path(folder)
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute((Path(__file__).parent/"warehouse/schema.sql").read_text())
        customers=[(int(r["customer_id"]),r["region"]) for r in read(folder,"customers.csv")]
        accounts=[(int(r["account_id"]),int(r["customer_id"])) for r in read(folder,"accounts.csv")]
        cur.executemany("INSERT INTO analytics.dim_customer VALUES (%s,%s) ON CONFLICT(customer_id) DO UPDATE SET region=excluded.region",customers)
        cur.executemany("INSERT INTO analytics.dim_account VALUES (%s,%s) ON CONFLICT(account_id) DO UPDATE SET customer_id=excluded.customer_id",accounts)
        known={a[0] for a in accounts}
        cur.execute("CREATE TEMP TABLE incoming (LIKE analytics.fact_transactions INCLUDING DEFAULTS) ON COMMIT DROP")
        seen=set()
        rejected=[]
        with cur.copy("COPY incoming FROM STDIN") as copy:
            for number,row in enumerate(read(folder,"transactions.csv"),2):
                try:
                    record=validate(row,known)
                    if record[0] in seen:
                        raise ValueError("Duplicate transaction ID")
                    seen.add(record[0])
                    copy.write_row(record)
                except (ValueError,KeyError,TypeError) as exc:
                    rejected.append((number,str(exc)[:200]))
        cur.execute("INSERT INTO analytics.dim_date SELECT DISTINCT day FROM incoming ON CONFLICT DO NOTHING")
        cur.execute("INSERT INTO analytics.fact_transactions SELECT * FROM incoming ON CONFLICT(transaction_id) DO UPDATE SET account_id=excluded.account_id,day=excluded.day,amount_cents=excluded.amount_cents,currency=excluded.currency,channel=excluded.channel,synthetic_fraud=excluded.synthetic_fraud")
        cur.execute("INSERT INTO analytics.pipeline_runs(accepted,rejected) VALUES (%s,%s) RETURNING run_id",(len(seen),len(rejected)))
        run_id=cur.fetchone()[0]
        cur.executemany("INSERT INTO analytics.quarantine VALUES (%s,%s,%s)",[(run_id,n,r) for n,r in rejected])
        return {"run_id":run_id,"accepted":len(seen),"rejected":len(rejected)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",default="data/synthetic")
    a=p.parse_args()
    print(load(a.input,os.environ["ANALYTICS_DATABASE_URL"]))
