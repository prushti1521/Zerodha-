"""Daily transaction value forecasting with chronological holdout and causal baselines."""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error


def evaluate(path: str, holdout_days: int = 90):
    t = pd.read_csv(path, parse_dates=["date"])
    daily = t.set_index("date")["amount_cents"].resample("D").sum().asfreq("D", fill_value=0) / 100.0
    if len(daily) < holdout_days + 35:
        holdout_days = max(7, len(daily) // 4)

    frame = pd.DataFrame(
        {
            "actual": daily,
            "weekly_naive": daily.shift(7),
            "rolling_mean": daily.shift(1).rolling(28).mean(),
            "lag_1": daily.shift(1),
            "rolling_7": daily.shift(1).rolling(7).mean(),
            "dow": daily.index.dayofweek,
        }
    ).dropna()

    train = frame.iloc[:-holdout_days]
    holdout = frame.iloc[-holdout_days:].copy()

    feat_cols = ["weekly_naive", "rolling_mean", "lag_1", "rolling_7", "dow"]
    ridge = Ridge(alpha=1.0, random_state=42)
    ridge.fit(train[feat_cols], train["actual"])
    holdout["ridge_seasonal"] = np.clip(ridge.predict(holdout[feat_cols]), 0, None)

    metrics = {}
    for col in ["weekly_naive", "rolling_mean", "ridge_seasonal"]:
        mae = float(mean_absolute_error(holdout["actual"], holdout[col]))
        rmse = float(root_mean_squared_error(holdout["actual"], holdout[col]))
        nonzero = holdout["actual"] > 0
        mape = float(np.mean(np.abs((holdout.loc[nonzero, "actual"] - holdout.loc[nonzero, col]) / holdout.loc[nonzero, "actual"])) * 100.0) if nonzero.any() else None
        metrics[col] = {
            "mae_cad": round(mae, 2),
            "rmse_cad": round(rmse, 2),
            "mape_pct": round(mape, 2) if mape is not None else None,
        }

    # Keep top-level weekly_naive / rolling_mean floats for backward compatibility if needed
    return {
        "synthetic": True,
        "holdout_days": int(len(holdout)),
        "train_days": int(len(train)),
        "weekly_naive": metrics["weekly_naive"]["mae_cad"],
        "rolling_mean": metrics["rolling_mean"]["mae_cad"],
        "models": metrics,
        "limitations": "Synthetic daily spend lacks macroeconomic shocks or holiday seasonality.",
    }
