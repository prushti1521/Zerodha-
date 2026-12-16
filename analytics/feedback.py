"""Train and evaluate a text classifier on externally supplied labeled synthetic feedback CSV."""
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

def evaluate(path):
    df=pd.read_csv(path).dropna(subset=["text","sentiment","template_group"])
    train,test=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(df,groups=df.template_group))
    model=make_pipeline(TfidfVectorizer(ngram_range=(1,2)),LogisticRegression(max_iter=1000))
    model.fit(df.iloc[train].text,df.iloc[train].sentiment)
    return classification_report(df.iloc[test].sentiment,model.predict(df.iloc[test].text),output_dict=True,zero_division=0)
