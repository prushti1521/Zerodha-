"""Customer RFM segmentation (with silhouette evaluation) and chronological churn prediction."""
from pathlib import Path
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def features(transactions: pd.DataFrame, accounts: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    t = transactions.merge(accounts, on="account_id")
    t = t[t["date"] < cutoff]
    if t.empty:
        return pd.DataFrame(columns=["frequency", "monetary", "recency"])
    f = t.groupby("customer_id").agg(
        last=("date", "max"),
        frequency=("transaction_id", "count"),
        monetary=("amount_cents", "sum"),
    )
    f["recency"] = (cutoff - f.pop("last")).dt.days
    return f


def analyze(folder: str):
    p = Path(folder)
    t = pd.read_csv(p / "transactions.csv", parse_dates=["date"])
    a = pd.read_csv(p / "accounts.csv")
    cutoff = t["date"].max() - pd.Timedelta(days=90)
    f = features(t, a, cutoff)
    x = StandardScaler().fit_transform(f)
    k = min(4, len(f))
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    f["segment"] = km.fit_predict(x)
    return f.reset_index()


def evaluate_segmentation(folder: str):
    segmented = analyze(folder)
    if len(segmented) < 10 or segmented["segment"].nunique() < 2:
        raise ValueError("Insufficient customer diversity for segmentation evaluation")
    x = StandardScaler().fit_transform(segmented[["frequency", "monetary", "recency"]])
    sil = float(silhouette_score(x, segmented["segment"]))
    profiles = (
        segmented.groupby("segment")
        .agg(
            customers=("customer_id", "count"),
            avg_recency_days=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary_cad=("monetary", lambda s: float(s.mean()) / 100.0),
        )
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )
    return {
        "synthetic": True,
        "customers_scored": int(len(segmented)),
        "n_clusters": int(segmented["segment"].nunique()),
        "silhouette_score": round(sil, 4),
        "cluster_profiles": profiles,
        "limitations": "RFM segments reflect uniform synthetic transaction timing rather than real customer lifecycle behavior.",
    }


def churn_evaluate(folder: str):
    p = Path(folder)
    t = pd.read_csv(p / "transactions.csv", parse_dates=["date"])
    a = pd.read_csv(p / "accounts.csv")
    end = t["date"].max()

    def sample(cut):
        f = features(t, a, cut)
        active = t[(t["date"] >= cut) & (t["date"] < cut + pd.Timedelta(days=90))].merge(a, on="account_id")["customer_id"]
        return f, (~f.index.isin(active)).astype(int)

    x_tr, y_tr = sample(end - pd.Timedelta(days=180))
    x_te, y_te = sample(end - pd.Timedelta(days=90))
    if len(set(y_tr)) < 2 or len(set(y_te)) < 2:
        return {
            "synthetic": True,
            "error": "Insufficient churn label variation in selected window",
            "train_rows": int(len(x_tr)),
            "test_rows": int(len(x_te)),
        }

    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(x_tr, y_tr)
    dummy_scores = dummy.predict_proba(x_te)[:, 1]

    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42))
    model.fit(x_tr, y_tr)
    scores = model.predict_proba(x_te)[:, 1]
    preds = model.predict(x_te)

    return {
        "synthetic": True,
        "train_rows": int(len(x_tr)),
        "test_rows": int(len(x_te)),
        "test_churn_rate": round(float(y_te.mean()), 4),
        "baseline_pr_auc": round(float(average_precision_score(y_te, dummy_scores)), 4),
        "pr_auc": round(float(average_precision_score(y_te, scores)), 4),
        "roc_auc": round(float(roc_auc_score(y_te, scores)), 4),
        "f1": round(float(f1_score(y_te, preds, zero_division=0)), 4),
        "limitations": "Chronological 90-day inactivity definition on synthetic data.",
    }
