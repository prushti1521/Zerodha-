"""Local retrieval and grounded answer generation; never executes user SQL."""
import json
import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from analytics.api import query
from analytics.llm import summarize
from analytics.semantic import similarities as neural_similarities

DOCUMENTS = {
    "summary": "total summary volume overall aggregate transaction count active accounts average ticket",
    "growth": "growth expansion percentage change mom increase rate",
    "monthly": "month monthly trend time series historical activity over time volume",
    "regions": "region regional province geographic exposure location distribution ontario quebec alberta on bc qc ab",
    "channels": "channel web mobile branch digital physical teller distribution mix",
    "fraud": "fraud synthetic fraud rate suspicious anomaly risk monitoring alerts",
    "cohorts": "customer cohorts retention segments active customers lifecycle repeat",
    "quality": "quality rejected pipeline ingestion validation quarantine errors accepted records failures",
    "freshness": "freshness fresh latest transaction day pipeline run lag recency",
    "forecast": "forecast prediction projected daily spend baseline mae rmse",
    "segments": "customer segmentation rfm clusters silhouette profile",
}

BLOCKED_TERMS = {
    "delete", "drop", "update", "insert", "password", "secret", "truncate",
    "alter", "grant", "revoke", "union", "exec", "execute", "system", "prompt",
    "ignore", "bypass", "token", "apikey", "api_key", "credit_card", "ssn",
}

NAMES = list(DOCUMENTS)
VECTORIZER = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
VECTORS = VECTORIZER.fit_transform([DOCUMENTS[n] for n in NAMES])


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z_]+", text.lower()))


def _load_ml_metric(section: str) -> dict:
    p = Path("data/processed/evaluation.json")
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        if section in data:
            return data[section]
    if section == "forecast":
        src = Path("data/synthetic/transactions.csv")
        if src.exists():
            from analytics.forecast import evaluate
            return evaluate(str(src))
    if section in {"segments", "segmentation"}:
        src = Path("data/synthetic/transactions.csv")
        if src.exists():
            from analytics.customer_models import evaluate_segmentation
            return evaluate_segmentation("data/synthetic")
    raise FileNotFoundError(f"ML evaluation cache unavailable for {section}")


def _ground_summary(metric: str, rows: list[dict]) -> str:
    if not rows:
        return f"No rows returned from approved synthetic metric '{metric}'."
    if metric == "summary":
        r = rows[0]
        return (
            f"Synthetic warehouse totals: {r.get('transactions', 0)} transactions totaling "
            f"${float(r.get('value', 0)):,.2f} CAD across {r.get('active_accounts', 0)} active accounts "
            f"(fraud rate {r.get('fraud_rate_pct', 0)}%)."
        )
    if metric == "regions":
        top = rows[0]
        return (
            f"Top synthetic region by value is {top['region']} ({top.get('region_name', top['region'])}) "
            f"with ${float(top['value']):,.2f} CAD across {top['transactions']} transactions."
        )
    if metric == "growth":
        latest = rows[-1]
        return (
            f"Latest synthetic month ({latest['month']}) recorded ${float(latest['transaction_value']):,.2f} CAD "
            f"(MoM growth: {latest.get('growth_pct')}%)."
        )
    if metric == "channels":
        top = rows[0]
        return (
            f"Top synthetic channel is {top['channel']} with {top['transactions']} transactions "
            f"and ${float(top['value']):,.2f} CAD."
        )
    if metric == "quality":
        latest = rows[0]
        return (
            f"Latest ETL run #{latest['run_id']} ({latest.get('source_format', 'CSV')}): "
            f"{latest['accepted']} accepted, {latest['rejected']} rejected, "
            f"reconciliation={latest.get('reconciliation_status', 'N/A')}."
        )
    if metric == "freshness":
        r = rows[0]
        return (
            f"Latest synthetic transaction day is {r['latest_transaction_day']}; "
            f"{r['warehouse_transactions']} rows loaded, {r['total_quarantined_rows']} total quarantined."
        )
    if metric == "forecast":
        r = rows[0]
        return (
            f"Synthetic daily spend forecast ({r.get('holdout_days')}d holdout): "
            f"weekly_naive MAE=${r.get('weekly_naive')} CAD, rolling_mean MAE=${r.get('rolling_mean')} CAD."
        )
    if metric == "segments":
        r = rows[0]
        return (
            f"Synthetic RFM segmentation scored {r.get('customers_scored')} customers into "
            f"{r.get('n_clusters')} clusters (silhouette={r.get('silhouette_score')})."
        )
    return f"Retrieved {len(rows)} rows from the approved synthetic {metric} metric."


def _intent_tokens(text: str) -> set[str]:
    aliases = {"transactions": "transaction", "accounts": "account", "provinces": "province",
               "regions": "region", "channels": "channel", "cohorts": "cohort",
               "clusters": "cluster", "segments": "segment", "customers": "customer",
               "records": "record", "errors": "error", "failures": "failure"}
    return {aliases.get(word, word) for word in tokens(text)}


def answer(question: str):
    q = tokens(question)
    if not q:
        return {"answer": "Please enter a non-empty analytical question.", "synthetic": True, "blocked": False}
    if q & BLOCKED_TERMS:
        return {
            "answer": "Only approved read-only synthetic metrics are supported.",
            "synthetic": True,
            "blocked": True,
        }

    if q & {"stock", "crypto", "bitcoin", "weather", "mortgage", "exchange"}:
        return {"answer": "Only synthetic warehouse analytics are supported, not live market data or financial advice.", "synthetic": True, "ambiguous": True}
    q = _intent_tokens(question)
    similarities = cosine_similarity(VECTORIZER.transform([question]), VECTORS)[0]
    neural = neural_similarities(question, [DOCUMENTS[n] for n in NAMES])
    if neural is not None:
        similarities = 0.5 * similarities + 0.5 * neural

    ranked = sorted(
        ((len(q & _intent_tokens(DOCUMENTS[name])) + float(similarities[i]), name) for i, name in enumerate(NAMES)),
        reverse=True,
    )
    score, metric = ranked[0]
    if {"growth", "mom"} & q or ({"expand", "expansion", "increase"} & q and {"month", "monthly"} & q):
        metric = "growth"
        score = max(score, 1.0)
    elif {"rfm", "segmentation", "silhouette"} & q:
        metric = "segments"
        score = max(score, 1.0)
    if len(q) < 2 or score < 0.45 or (metric == ranked[0][1] and score - ranked[1][0] < 0.15) or not (q & _intent_tokens(DOCUMENTS[metric]) or (metric == "growth" and {"expand", "expansion", "increase"} & q)):
        return {
            "answer": (
                "Unsupported or ambiguous question. Ask about transaction totals, monthly growth, "
                "regional exposure, channels, fraud monitoring, customer cohorts, data quality, freshness, or forecasts."
            ),
            "synthetic": True,
            "ambiguous": True,
        }

    if metric in {"forecast", "segments"}:
        try:
            ml_res = _load_ml_metric("forecast" if metric == "forecast" else "segmentation")
            rows = [ml_res]
        except FileNotFoundError:
            return {
                "answer": f"Synthetic {metric} evaluation cache is not generated yet. Run evaluation first.",
                "synthetic": True,
            }
    else:
        rows = query(metric)

    fallback = _ground_summary(metric, rows)
    return {
        "source": f"analytics.{metric}",
        "citations": [{"id": metric, "description": DOCUMENTS[metric], "source": "approved warehouse metric"}],
        "synthetic": True,
        "confidence": round(float(score), 4),
        "rows": rows,
        "answer": summarize(metric, rows, fallback),
    }
