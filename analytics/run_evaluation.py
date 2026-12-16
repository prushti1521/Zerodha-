import json
from pathlib import Path
from analytics.models import evaluate
from analytics.forecast import evaluate as forecast
from analytics.credit import evaluate as credit
from analytics.export_excel import export
def run():
    p=Path("data/processed");p.mkdir(parents=True,exist_ok=True)
    source="data/synthetic/transactions.csv"
    results={"fraud":evaluate(source),"forecast":forecast(source),"credit":credit()}
    (p/"evaluation.json").write_text(json.dumps(results,indent=2,default=float))
    export(p)
if __name__=="__main__":run()
