import pandas as pd,re
L=pd.read_parquet('bot/labels.parquet'); k=pd.read_parquet('bot/key2.parquet').set_index('n'); R=[]
for l in open('bot/out/late90.txt').read().strip().split('\n'):
    p=l.split('|')
    if len(p)==4 and p[0].isdigit() and int(p[0]) in k.index and p[1] in 'BS': R.append((int(p[0]),p[1],p[2],p[3].strip()))
r=pd.DataFrame(R,columns=['n','side','guess','why']).set_index('n').join(k); new=r[r.rep==0]; rep=k[k.rep>0]; a=rep.rep.map(L.side).fillna('-'); b=pd.Series(r.side).reindex(rep.index).fillna('-'); print('repeat check',len(rep)); print(pd.crosstab(a,b)); both=(a!='-')&(b!='-'); print('same side when both traded',round((a[both]==b[both]).mean(),3),'n',both.sum())
cols=['side','guess','why','id','t','txt','a','src','crypto']; O=pd.concat([L[cols],new[cols]]); O.index.name='n'; O.to_parquet('bot/labels_all.parquet'); print(len(L),'+',len(new),'=',len(O))
