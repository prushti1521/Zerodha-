import pandas as pd
from sklearn.metrics import mean_absolute_error

def evaluate(path):
    t=pd.read_csv(path,parse_dates=["date"])
    daily=t.set_index("date").amount_cents.resample("D").sum().asfreq("D",fill_value=0)
    forecast=pd.DataFrame({"actual":daily,"weekly_naive":daily.shift(7),"rolling_mean":daily.shift(1).rolling(28).mean()}).dropna()
    holdout=forecast.iloc[-90:]
    return {c:float(mean_absolute_error(holdout.actual,holdout[c]))/100 for c in ["weekly_naive","rolling_mean"]}
