"""Local retrieval and grounded answer generation; never executes user SQL."""
import re
from analytics.api import query
DOCUMENTS={
 "quality":"quality rejected pipeline ingestion validation quarantine errors accepted records",
 "regions":"region regional province geographic exposure location distribution",
 "monthly":"month monthly trend time series historical activity over time",
 "summary":"total summary volume overall aggregate transaction count active accounts"
}
def tokens(text):
    return set(re.findall(r"[a-z]+",text.lower()))
def answer(question):
    q=tokens(question)
    if q & {"delete","drop","update","insert","password","secret","truncate","alter","grant","revoke"}:
        return {"answer":"Only approved read-only synthetic metrics are supported."}
    ranked=sorted(((len(q & tokens(doc)),name) for name,doc in DOCUMENTS.items()),reverse=True)
    score,metric=ranked[0]
    if not score or score==ranked[1][0]:
        return {"answer":"Unsupported or ambiguous question. Ask about monthly activity, regions, totals or data quality."}
    rows=query(metric)
    return {"source":"analytics."+metric,"citations":[{"id":metric,"description":DOCUMENTS[metric],"source":"approved warehouse metric"}],"synthetic":True,"rows":rows,"answer":f"Retrieved {len(rows)} rows from the approved {metric} metric. Values are synthetic."}
