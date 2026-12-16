# Machine Learning Evaluation (Synthetic Data)

Evaluated deterministically (`seed=42`) on `data/synthetic/transactions.csv` (small dataset: 2,000 transactions; chronological 80/20 split: 1,600 train / 400 test) and synthetic feedback/credit suites.

| Model / Task | Baseline | Evaluated Metric(s) | Limitations |
|---|---|---|---|
| **Fraud: Majority Baseline** (`models.py`) | — | PR-AUC: `0.015`, ROC-AUC: `0.500`, F1: `0.000` | Trivial baseline |
| **Fraud: Logistic Regression** (`models.py`) | Majority | PR-AUC: `0.8367`, ROC-AUC: `0.8786`, F1: `0.9091` (thresh `0.9978`, Brier `0.044`) | Synthetic amount-fraud correlation |
| **Fraud: Random Forest** (`models.py`) | Majority | PR-AUC: `0.8358`, ROC-AUC: `0.9146`, F1: `0.9091` (thresh `0.82`, Brier `0.0031`) | Synthetic amount-fraud correlation |
| **Fraud: Isolation Forest** (`models.py`) | Majority | PR-AUC: `0.8385`, ROC-AUC: `0.9201`, F1: `0.7692` | Unsupervised anomaly score |
| **RFM Segmentation** (`customer_models.py`) | — | 4 clusters, 100 customers, Silhouette: `0.3461` | Uniform synthetic timing |
| **Churn Prediction** (`customer_models.py`) | PR-AUC `0.2300` | PR-AUC: `0.2996`, ROC-AUC: `0.6471`, F1: `0.3860` | 90-day inactivity on synthetic data |
| **Daily Forecast** (`forecast.py`, 90d holdout) | `weekly_naive` MAE `$625.99` | `rolling_mean` MAE `$455.63`, `ridge_seasonal` MAE `$437.20` (RMSE `$690.94`) | No macro/holiday shocks |
| **NLP Feedback** (`feedback.py`, `StratifiedGroupKFold`) | Majority Acc `0.2407` | Accuracy: `0.7407`, Macro-F1: `0.7722` | Synthetic template-grouped text |
| **Credit Risk** (`credit.py`, n=50,000) | PR-AUC `0.2338` | ROC-AUC: `0.7264`, PR-AUC: `0.4792`, Brier: `0.1549` | Strictly educational simulation |
