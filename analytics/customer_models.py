import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

def features(transactions, accounts, cutoff):
    t=transactions.merge(accounts,on="account_id")
    t=t[t.date<cutoff]
    f=t.groupby("customer_id").agg(last=("date","max"),frequency=("transaction_id","count"),monetary=("amount_cents","sum"))
    f["recency"]=(cutoff-f.pop("last")).dt.days
    return f

def analyze(folder):
    from pathlib import Path
    p=Path(folder)
    t=pd.read_csv(p/"transactions.csv",parse_dates=["date"])
    a=pd.read_csv(p/"accounts.csv")
    cutoff=t.date.max()-pd.Timedelta(days=90)
    f=features(t,a,cutoff)
    x=StandardScaler().fit_transform(f)
    f["segment"]=KMeans(n_clusters=4,random_state=42,n_init=10).fit_predict(x)
    return f.reset_index()

def churn_evaluate(folder):
    from pathlib import Path
    p=Path(folder)
    t=pd.read_csv(p/"transactions.csv",parse_dates=["date"])
    a=pd.read_csv(p/"accounts.csv")
    end=t.date.max()
    def sample(cut):
        f=features(t,a,cut)
        active=t[(t.date>=cut)&(t.date<cut+pd.Timedelta(days=90))].merge(a,on="account_id").customer_id
        return f,(~f.index.isin(active)).astype(int)
    x,y=sample(end-pd.Timedelta(days=180))
    xt,yt=sample(end-pd.Timedelta(days=90))
    from sklearn.pipeline import make_pipeline
    model=make_pipeline(StandardScaler(),LogisticRegression(class_weight="balanced",max_iter=1000))
    model.fit(x,y)
    return {"synthetic":True,"pr_auc":float(average_precision_score(yt,model.predict_proba(xt)[:,1]))}
