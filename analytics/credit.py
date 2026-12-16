"""Experimental synthetic credit classifier, not for real lending decisions."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score

def evaluate(n=50000,seed=42):
    rng=np.random.default_rng(seed)
    income=rng.lognormal(10.8,.6,n)
    debt_ratio=rng.beta(2,5,n)
    missed=rng.poisson(.7,n)
    x=np.column_stack([income,debt_ratio,missed])
    logits=-3+4*debt_ratio+.7*missed
    y=rng.binomial(1,1/(1+np.exp(-logits)))
    a,b,c,d=train_test_split(x,y,test_size=.2,random_state=seed,stratify=y)
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000))
    model.fit(a,c)
    scores=model.predict_proba(b)[:,1]
    return {"synthetic":True,"roc_auc":float(roc_auc_score(d,scores)),"pr_auc":float(average_precision_score(d,scores))}
