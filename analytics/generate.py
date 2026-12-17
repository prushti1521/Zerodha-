"""Deterministic synthetic transaction dataset; no real customer data."""
import argparse
import csv
import random
from pathlib import Path
from datetime import date, timedelta

def generate(output, customers=25000, accounts=40000, transactions=1000000, seed=42):
    if not 0 < customers <= accounts or transactions < 0:
        raise ValueError("Invalid dataset size")
    rng = random.Random(seed)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    def write(name, header, rows):
        with (output / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)
    write("customers.csv", ["customer_id","region"], ((i,rng.choice(["ON","BC","QC","AB"])) for i in range(1,customers+1)))
    write("accounts.csv", ["account_id","customer_id"], ((i,1+(i-1)%customers) for i in range(1,accounts+1)))
    def rows():
        for i in range(1,transactions+1):
            fraud = rng.random() < .015
            cents = rng.randint(100, 500000 if fraud else 50000)
            yield i,rng.randint(1,accounts),date(2023,1,1)+timedelta(days=rng.randrange(1096)),cents,"CAD",rng.choice(["WEB","BRANCH","MOBILE"]),int(fraud)
    write("transactions.csv", ["transaction_id","account_id","date","amount_cents","currency","channel","synthetic_fraud"], rows())

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",default="data/synthetic")
    p.add_argument("--size",choices=["small","medium","large"],default="small")
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    sizes={"small":(100,160,2000),"medium":(2500,4000,100000),"large":(25000,40000,1000000)}
    generate(a.output,*sizes[a.size],seed=a.seed)
