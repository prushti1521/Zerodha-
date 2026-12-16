"""Statistical analysis, confidence intervals, and hypothesis testing on synthetic transactions."""
import math
import pandas as pd
from scipy import stats


def evaluate_statistics(path: str) -> dict:
    df = pd.read_csv(path)
    amounts = df["amount_cents"].astype(float) / 100.0
    n = len(amounts)
    mean_val = float(amounts.mean())
    std_val = float(amounts.std(ddof=1))
    se = std_val / math.sqrt(max(1, n))
    ci_low, ci_high = stats.t.interval(0.95, df=max(1, n - 1), loc=mean_val, scale=se)

    fraud_amt = amounts[df["synthetic_fraud"] == 1]
    legit_amt = amounts[df["synthetic_fraud"] == 0]
    t_stat, t_pval = stats.ttest_ind(fraud_amt, legit_amt, equal_var=False)

    contingency = pd.crosstab(df["channel"], df["synthetic_fraud"])
    chi2_stat, chi2_pval, dof, _ = stats.chi2_contingency(contingency)

    return {
        "synthetic": True,
        "sample_size": int(n),
        "descriptive": {
            "mean_cad": round(mean_val, 2),
            "median_cad": round(float(amounts.median()), 2),
            "std_cad": round(std_val, 2),
            "p95_cad": round(float(amounts.quantile(0.95)), 2),
            "ci_95_mean_cad": [round(float(ci_low), 2), round(float(ci_high), 2)],
        },
        "welch_t_test_fraud_vs_legit": {
            "fraud_mean_cad": round(float(fraud_amt.mean()), 2),
            "legit_mean_cad": round(float(legit_amt.mean()), 2),
            "t_statistic": round(float(t_stat), 4),
            "p_value": float(t_pval),
            "significant_at_0_05": bool(t_pval < 0.05),
        },
        "chi_square_channel_vs_fraud": {
            "chi2_statistic": round(float(chi2_stat), 4),
            "dof": int(dof),
            "p_value": float(chi2_pval),
            "significant_at_0_05": bool(chi2_pval < 0.05),
        },
    }
