"""Deterministic metric routing; no arbitrary SQL or external LLM."""
from analytics.api import query
def answer(question):
    q=question.lower().strip()
    if any(x in q for x in ("delete","drop","update","insert","password","secret")):
        return {"answer":"Only approved read-only synthetic metrics are supported."}
    for words,metric in [(("quality","rejected","pipeline"),"quality"),(("region","province"),"regions"),(("month","trend"),"monthly"),(("total","summary","volume"),"summary")]:
        if any(w in q for w in words):
            return {"source":"analytics."+metric,"synthetic":True,"rows":query(metric)}
    return {"answer":"Unsupported question. Ask about monthly activity, regions, totals or data quality."}
