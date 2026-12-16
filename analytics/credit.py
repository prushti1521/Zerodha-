"""Educational synthetic credit classifier; strictly non-production and not for lending decisions."""
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def evaluate(n: int = 50000, seed: int = 42):
    rng = np.random.default_rng(seed)
    income = rng.lognormal(10.8, 0.6, n)
    debt_ratio = rng.beta(2, 5, n)
    missed = rng.poisson(0.7, n)
    x = np.column_stack([income, debt_ratio, missed])
    logits = -3 + 4 * debt_ratio + 0.7 * missed
    y = rng.binomial(1, 1 / (1 + np.exp(-logits)))

    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, random_state=seed, stratify=y)

    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(x_tr, y_tr)
    dummy_scores = dummy.predict_proba(x_te)[:, 1]

    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=seed))
    model.fit(x_tr, y_tr)
    scores = model.predict_proba(x_te)[:, 1]
    preds = model.predict(x_te)

    return {
        "synthetic": True,
        "educational_only": True,
        "positive_rate": round(float(y_te.mean()), 4),
        "baseline_pr_auc": round(float(average_precision_score(y_te, dummy_scores)), 4),
        "roc_auc": round(float(roc_auc_score(y_te, scores)), 4),
        "pr_auc": round(float(average_precision_score(y_te, scores)), 4),
        "f1": round(float(f1_score(y_te, preds, zero_division=0)), 4),
        "brier_score": round(float(brier_score_loss(y_te, scores)), 4),
        "limitations": "Purely synthetic logistic simulation for educational demonstration; never use for real credit underwriting.",
    }
