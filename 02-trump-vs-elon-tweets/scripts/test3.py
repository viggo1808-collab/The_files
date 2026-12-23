"""TEST 3: can the words predict the direction? Bitcoin, next 60 minutes. Rules: RULES.md."""
import numpy as np,pandas as pd,json,warnings; warnings.filterwarnings('ignore')
from ev import *
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
A=pd.read_parquet('posts.parquet'); B=Coin('BTC'); A['r']=B.raw(A.t,60); A=A[A.has_text&A.r.notna()&(A.t>='2015-07-01')&(A.r!=0)]; O={}
for a in 'TE':
    d=A[A.a==a].sort_values('t'); P=[]; first=2018 if a=='T' else 2020
    for y in range(first,2027):
        tr=d[d.t<f'{y}-01-01']; te=d[(d.t>=f'{y}-01-01')&(d.t<f'{y+1}-01-01')]
        if len(tr)<500 or len(te)<50: continue
        v=TfidfVectorizer(ngram_range=(1,2),min_df=5,max_features=30000,sublinear_tf=True); X=v.fit_transform(tr.clean); m=LogisticRegression(C=.3,max_iter=400).fit(X,tr.r>0); p=m.predict_proba(v.transform(te.clean))[:,1]; P.append(pd.DataFrame(dict(y=y,p=p,r=te.r.values,day=te.t.dt.floor('D').values)))
    q=pd.concat(P); hit=((q.p>.5)==(q.r>0)); b=boot(hit.values.astype(float),q.day.values); O[a]=dict(n=len(q),hit=float(hit.mean()),lo=float(np.quantile(b,.025)),hi=float(np.quantile(b,.975)),auc=float(roc_auc_score(q.r>0,q.p)),up_share=float((q.r>0).mean()),by_year={int(y):[len(g),round(float(((g.p>.5)==(g.r>0)).mean()),4),round(float(roc_auc_score(g.r>0,g.p)),4)] for y,g in q.groupby('y')},mean_bp=float((np.sign(q.p-.5)*q.r).mean()*1e4))
json.dump(O,open('res3.json','w')); print(json.dumps(O,indent=1))
