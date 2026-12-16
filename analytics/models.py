"""Experimental fraud classification on synthetic data; chronological holdout with baseline and threshold tuning."""
import argparse
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def _add_causal_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    dt = pd.to_datetime(out["date"])
    out["log_amount"] = np.log1p(out["amount_cents"].clip(lower=0))
    out["day_of_week"] = dt.dt.dayofweek
    out["is_weekend"] = (out["day_of_week"] >= 5).astype(int)
    return out


def _best_f1_threshold(y_true: pd.Series, scores: np.ndarray) -> float:
    prec, rec, thresholds = precision_recall_curve(y_true, scores)
    if len(thresholds) == 0:
        return 0.5
    f1s = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    idx = int(np.argmax(f1s))
    return float(thresholds[idx])


def evaluate(path: str):
    df = pd.read_csv(path).sort_values(["date", "transaction_id"]).reset_index(drop=True)
    if len(df) < 50:
        raise ValueError("At least 50 rows required for chronological fraud evaluation")
    df = _add_causal_features(df)

    cut = int(len(df) * 0.8)
    train_full, test = df.iloc[:cut], df.iloc[cut:]
    val_cut = int(len(train_full) * 0.8)
    train_sub, val_sub = train_full.iloc[:val_cut], train_full.iloc[val_cut:]

    cols = ["amount_cents", "log_amount", "channel", "day_of_week", "is_weekend"]
    x_tr, y_tr = train_full[cols], train_full["synthetic_fraud"]
    x_te, y_te = test[cols], test["synthetic_fraud"]
    if y_tr.nunique() != 2 or y_te.nunique() != 2:
        raise ValueError("Both train and test splits require both fraud and non-fraud labels")

    def prep():
        return ColumnTransformer(
            [
                ("num", StandardScaler(), ["amount_cents", "log_amount", "day_of_week", "is_weekend"]),
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["channel"]),
            ]
        )

    results = {}

    # Majority-class baseline
    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(x_tr, y_tr)
    dummy_scores = dummy.predict_proba(x_te)[:, 1]
    dummy_pred = dummy.predict(x_te)
    results["baseline_majority"] = {
        "pr_auc": float(average_precision_score(y_te, dummy_scores)),
        "roc_auc": float(roc_auc_score(y_te, dummy_scores)),
        "precision": float(precision_score(y_te, dummy_pred, zero_division=0)),
        "recall": float(recall_score(y_te, dummy_pred, zero_division=0)),
        "f1": float(f1_score(y_te, dummy_pred, zero_division=0)),
        "threshold": 0.5,
    }

    for name, model in [
        ("logistic", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)),
        ("forest", RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42, n_jobs=-1)),
        ("isolation", IsolationForest(random_state=42, contamination=float(max(0.005, min(0.2, y_tr.mean()))))),
    ]:
        if name == "isolation":
            pipe = make_pipeline(prep(), model)
            pipe.fit(x_tr)
            scores = -pipe.decision_function(x_te)
            pred = (scores > 0).astype(int)
            thresh = 0.0
            brier = None
        else:
            # Tune probability threshold strictly on train validation slice (no test leakage)
            if train_sub["synthetic_fraud"].nunique() == 2 and val_sub["synthetic_fraud"].nunique() == 2:
                val_pipe = make_pipeline(prep(), model)
                val_pipe.fit(train_sub[cols], train_sub["synthetic_fraud"])
                val_scores = val_pipe.predict_proba(val_sub[cols])[:, 1]
                thresh = _best_f1_threshold(val_sub["synthetic_fraud"], val_scores)
            else:
                thresh = 0.5

            pipe = make_pipeline(prep(), model)
            pipe.fit(x_tr, y_tr)
            scores = pipe.predict_proba(x_te)[:, 1]
            pred = (scores >= thresh).astype(int)
            brier = float(brier_score_loss(y_te, scores))

        results[name] = {
            "pr_auc": float(average_precision_score(y_te, scores)),
            "roc_auc": float(roc_auc_score(y_te, scores)),
            "precision": float(precision_score(y_te, pred, zero_division=0)),
            "recall": float(recall_score(y_te, pred, zero_division=0)),
            "f1": float(f1_score(y_te, pred, zero_division=0)),
            "threshold": round(thresh, 4),
            "brier_score": round(brier, 4) if brier is not None else None,
        }
        if name in ("logistic", "forest"):
            feat_names = list(pipe.named_steps["columntransformer"].get_feature_names_out())
            estimator = pipe.named_steps[list(pipe.named_steps)[-1]]
            raw_imp = estimator.coef_[0] if name == "logistic" else estimator.feature_importances_
            results[name]["explainability"] = [
                {"feature": fn, "importance": round(float(val), 4)}
                for fn, val in sorted(zip(feat_names, raw_imp), key=lambda x: abs(x[1]), reverse=True)
            ]

    return {
        "synthetic": True,
        "train_rows": len(train_full),
        "test_rows": len(test),
        "class_imbalance": {
            "train_fraud_rate": round(float(y_tr.mean()), 4),
            "test_fraud_rate": round(float(y_te.mean()), 4),
            "fraud_count_test": int(y_te.sum()),
        },
        "metrics": results,
        "limitations": (
            "Trained on synthetic data where fraud is correlated with higher transaction amounts; "
            "not calibrated for real-world payment fraud."
        ),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    print(json.dumps(evaluate(p.parse_args().csv), indent=2))
