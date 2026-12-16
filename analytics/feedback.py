"""Train and evaluate a text classifier on synthetic labeled financial feedback with group split."""
import random
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline

TEMPLATES = [
    ("positive", "Fast {channel} transfer and clear fee breakdown, very helpful", "g_pos_1"),
    ("positive", "Mobile deposit cleared fast with clear instant alert", "g_pos_2"),
    ("positive", "Helpful support team resolved my account transfer quickly", "g_pos_3"),
    ("positive", "Smooth portfolio summary and helpful monthly statement", "g_pos_4"),
    ("positive", "Great {channel} experience and fast settlement", "g_pos_5"),
    ("positive", "Clear fee breakdown and smooth {channel} deposit", "g_pos_6"),
    ("negative", "Unexpected hold placed on my {channel} payment, slow support", "g_neg_1"),
    ("negative", "App froze during {channel} checkout and timed out, slow", "g_neg_2"),
    ("negative", "Unexpected fee charged on transfer and slow resolution", "g_neg_3"),
    ("negative", "Slow verification delay blocked my {channel} withdrawal", "g_neg_4"),
    ("negative", "Transfer failed on {channel} and hold was unexpected", "g_neg_5"),
    ("negative", "Timed out during {channel} withdrawal with confusing error", "g_neg_6"),
    ("neutral", "Checked my {channel} balance and downloaded CSV statement", "g_neu_1"),
    ("neutral", "Updated mailing address for quarterly tax statement", "g_neu_2"),
    ("neutral", "Reviewed recent transactions in CAD account statement", "g_neu_3"),
    ("neutral", "Scheduled recurring bill payment for next week", "g_neu_4"),
    ("neutral", "Downloaded monthly CSV statement from {channel} portal", "g_neu_5"),
    ("neutral", "Checked account settings and updated notification preference", "g_neu_6"),
]


def generate_synthetic_feedback(seed: int = 42, n: int = 240) -> pd.DataFrame:
    rng = random.Random(seed)
    channels = ["web", "mobile", "branch"]
    rows = []
    for i in range(n):
        sentiment, tmpl, grp = TEMPLATES[i % len(TEMPLATES)]
        text = tmpl.format(channel=rng.choice(channels)) + f" (ref #{100 + (i % 7)})"
        rows.append({"text": text, "sentiment": sentiment, "template_group": grp})
    return pd.DataFrame(rows)


def evaluate(path: str | None = None):
    df = pd.read_csv(path).dropna(subset=["text", "sentiment", "template_group"]) if path else generate_synthetic_feedback()
    train_idx, test_idx = next(
        StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42).split(
            df["text"], df["sentiment"], groups=df["template_group"]
        )
    )
    x_tr, y_tr = df.iloc[train_idx]["text"], df.iloc[train_idx]["sentiment"]
    x_te, y_te = df.iloc[test_idx]["text"], df.iloc[test_idx]["sentiment"]

    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(x_tr, y_tr)
    baseline_acc = float(accuracy_score(y_te, dummy.predict(x_te)))

    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000, random_state=42))
    model.fit(x_tr, y_tr)
    preds = model.predict(x_te)

    return {
        "synthetic": True,
        "train_rows": int(len(x_tr)),
        "test_rows": int(len(x_te)),
        "baseline_accuracy": round(baseline_acc, 4),
        "accuracy": round(float(accuracy_score(y_te, preds)), 4),
        "macro_f1": round(float(f1_score(y_te, preds, average="macro", zero_division=0)), 4),
        "report": classification_report(y_te, preds, output_dict=True, zero_division=0),
        "limitations": "Evaluated on synthetic template-grouped customer feedback; not trained on real support tickets.",
    }
