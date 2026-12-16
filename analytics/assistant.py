"""Local retrieval and grounded answer generation; never executes user SQL."""
import re
from analytics.api import query
from analytics.llm import summarize
from analytics.semantic import similarities as neural_similarities
DOCUMENTS={
 "quality":"quality rejected pipeline ingestion validation quarantine errors accepted records",
 "regions":"region regional province geographic exposure location distribution",
 "monthly":"month monthly trend time series historical activity over time",
 "summary":"total summary volume overall aggregate transaction count active accounts"
}
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
NAMES=list(DOCUMENTS)
VECTORIZER=TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5))
VECTORS=VECTORIZER.fit_transform([DOCUMENTS[n] for n in NAMES])
def tokens(text):
    return set(re.findall(r"[a-z]+",text.lower()))
def answer(question):
    q=tokens(question)
    if q & {"delete","drop","update","insert","password","secret","truncate","alter","grant","revoke"}:
        return {"answer":"Only approved read-only synthetic metrics are supported."}
    similarities=cosine_similarity(VECTORIZER.transform([question]),VECTORS)[0]
    neural=neural_similarities(question,[DOCUMENTS[n] for n in NAMES])
    if neural is not None:
        similarities=0.5*similarities+0.5*neural
    ranked=sorted(((len(q & tokens(DOCUMENTS[name]))+float(similarities[i]),name) for i,name in enumerate(NAMES)),reverse=True)
    score,metric=ranked[0]
    if score < 0.35 or score-ranked[1][0] < 0.15:
        return {"answer":"Unsupported or ambiguous question. Ask about monthly activity, regions, totals or data quality."}
    rows=query(metric)
    return {"source":"analytics."+metric,"citations":[{"id":metric,"description":DOCUMENTS[metric],"source":"approved warehouse metric"}],"synthetic":True,"rows":rows,"answer":summarize(metric,rows,f"Retrieved {len(rows)} rows from the approved {metric} metric. Values are synthetic.")}
