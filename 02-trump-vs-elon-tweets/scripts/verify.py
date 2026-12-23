"""Independent check: straight from the raw files, different code path, true random baseline draws."""
import numpy as np,glob,datetime as D,pandas as pd,zipfile,json
def load(c):
    d={}
    for f in glob.glob(f'px/cb/{c}_*.npy'):
        for r in np.load(f): d[int(r[0])//60]=r[3]
    if c=='DOGE':
        for f in glob.glob('px/bn/*.zip'):
            z=zipfile.ZipFile(f)
            for l in z.open(z.namelist()[0]):
                p=l.decode().split(','); 
                if p[0].isdigit(): d.setdefault(int(p[0])//60000,float(p[1]))
    return d
rng=np.random.default_rng(99); A=pd.read_parquet('posts.parquet'); lo=pd.Timestamp('2022-02-14 15:54'); 
def move(d,m,h):
    a,b=d.get(m),d.get(m+h); return None if a is None or b is None else b/a-1
for c in ('BTC','DOGE'):
    d=load(c)
    for who in 'TE':
        for st in ('all','crypto'):
            q=A[(A.a==who)&(A.t>=lo)]; q=q[q.crypto] if st=='crypto' else q.sample(6000,random_state=1) if len(q)>6000 else q
            for h in (15,60):
                ex=[]
                for t in q.t:
                    m=int(t.timestamp())//60+1; x=move(d,m,h)
                    if x is None: continue
                    base=[]; nd=t.days_in_month; k=40 if st=='all' else 400
                    for _ in range(k):
                        s=int(D.datetime(t.year,t.month,int(rng.integers(1,nd+1)),t.hour,int(rng.integers(0,60)),tzinfo=D.timezone.utc).timestamp())//60; y=move(d,s,h)
                        if y is not None: base.append(abs(y))
                    if len(base)>k/3: ex.append(abs(x)-np.mean(base))
                print(c,who,st,h,'n',len(ex),'extra bp',round(np.mean(ex)*1e4,2))
# bot equity recomputed from the trade list alone
d={'BTC':load('BTC'),'DOGE':load('DOGE')}; d['ETH']=d['BTC']
for a in 'TE':
    T=pd.read_parquet(f'trades_{a}.parquet'); e=n=10000.; last=0; bad=0
    for r in T.itertuples():
        m=int(r.t.timestamp())//60+1; bad+=m<last; last=m+60; o=d[r.coin]; p0=o.get(m); p1=o.get(m+60)
        x=(p1/p0-1) if p0 and p1 else r.move; x=x if r.side=='B' else -x; e*=1+x; n*=(1+x)*.999*.999
    print('bot',a,len(T),round(e,1),round(n,4),'overlaps',bad)
