import csv
import random
from pathlib import Path
from datetime import date,timedelta

def generate(folder="data/synthetic",seed=42,orders=250000,feedback=100000,accounts=40000):
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    rng=random.Random(seed)
    def write(name,header,rows):
        with (p/name).open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(header);w.writerows(rows)
    write("instruments.csv",["instrument_id","symbol"],((i,f"SYN{i:03}") for i in range(1,101)))
    def prices():
        for i in range(1,101):
            price=10000
            for d in range(1096):
                price=max(100,price+rng.randint(-200,200))
                yield i,date(2023,1,1)+timedelta(days=d),price
    write("market_prices.csv",["instrument_id","date","close_cents"],prices())
    write("orders.csv",["order_id","account_id","instrument_id","quantity","side"],((i,rng.randint(1,accounts),rng.randint(1,100),rng.randint(1,100),rng.choice(["BUY","SELL"])) for i in range(1,orders+1)))
    templates=[("Excellent service","positive"),("Helpful support","positive"),("Fast response","positive"),("Very slow service","negative"),("Poor support","negative"),("Unresolved issue","negative"),("Account opened","neutral"),("Statement received","neutral"),("Order submitted","neutral")]
    def comments():
        for i in range(1,feedback+1):
            j=rng.randrange(len(templates));msg,label=templates[j]
            yield i,msg,label,j
    write("feedback.csv",["feedback_id","text","sentiment","template_group"],comments())
if __name__=="__main__":
    generate()
