import json
from pathlib import Path
from analytics.models import evaluate as evaluate_fraud
from analytics.customer_models import evaluate_segmentation, churn_evaluate
from analytics.forecast import evaluate as evaluate_forecast
from analytics.feedback import evaluate as evaluate_feedback
from analytics.credit import evaluate as evaluate_credit
from analytics.stats import evaluate_statistics
from analytics.export_excel import export


def run():
    p = Path("data/processed")
    p.mkdir(parents=True, exist_ok=True)
    source = "data/synthetic/transactions.csv"
    results = {
        "fraud": evaluate_fraud(source),
        "segmentation": evaluate_segmentation("data/synthetic"),
        "churn": churn_evaluate("data/synthetic"),
        "forecast": evaluate_forecast(source),
        "feedback": evaluate_feedback(),
        "credit": evaluate_credit(),
        "statistics": evaluate_statistics(source),
    }
    (p / "evaluation.json").write_text(json.dumps(results, indent=2, default=float))
    export(p)
    return results


if __name__ == "__main__":
    run()
