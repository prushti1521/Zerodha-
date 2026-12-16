"""Experimental fraud classification on synthetic data; chronological holdout."""
import argparse
import json
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score, precision_score, recall_score

def evaluate(path):
    df=pd.read_csv(path).sort_values(["date","transaction_id"])
    cut=int(len(df)*.8)
    train,test=df.iloc[:cut],df.iloc[cut:]
    cols=["amount_cents","channel"]
    x,y=train[cols],train.synthetic_fraud
    xt,yt=test[cols],test.synthetic_fraud
    if y.nunique()!=2 or yt.nunique()!=2:
        raise ValueError("Both splits require both labels")
    def prep():
        return ColumnTransformer([("amount",StandardScaler(),["amount_cents"]),("channel",OneHotEncoder(handle_unknown="ignore",sparse_output=False),["channel"])])
    results={}
    for name,model in [("logistic",LogisticRegression(class_weight="balanced",max_iter=1000)),("forest",RandomForestClassifier(n_estimators=100,class_weight="balanced",random_state=42,n_jobs=-1)),("isolation",IsolationForest(random_state=42,contamination=.015))]:
        pipe=make_pipeline(prep(),model)
        if name=="isolation":
            pipe.fit(x)
            scores=-pipe.decision_function(xt)
            pred=(scores>0).astype(int)
        else:
            pipe.fit(x,y)
            scores=pipe.predict_proba(xt)[:,1]
            pred=pipe.predict(xt)
        results[name]={"pr_auc":average_precision_score(yt,scores),"roc_auc":roc_auc_score(yt,scores),"precision":precision_score(yt,pred,zero_division=0),"recall":recall_score(yt,pred,zero_division=0)}
    return {"synthetic":True,"train":len(train),"test":len(test),"metrics":results}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("csv")
    print(json.dumps(evaluate(p.parse_args().csv),indent=2))
