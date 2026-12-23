import pandas as pd,numpy as np,json
from ev import *
A=pd.read_parquet('posts.parquet').reset_index(drop=True); C={c:Coin(c) for c in ('BTC','DOGE')}; A=A[(A.t>=FULL[0])&(A.t<=FULL[1])].reset_index(drop=True); F=[]
for c,G in C.items(): F.append(pd.DataFrame(dict(t=A.t,who=A.a,crypto=A.crypto,coin=c,move60_pct=G.raw(A.t,60)*100,move5_pct=G.raw(A.t,5)*100,before60_pct=G.raw(A.t,'pre')*100,normal60_pct=G.base(A.t,60)*100,text=A.clean)))
F=pd.concat(F,ignore_index=True).dropna(subset=['move60_pct'])
def top(q,n=10):
    q=q.sort_values('move60_pct',key=np.abs,ascending=False); keep=[]
    for r in q.itertuples(index=False):
        if all(abs((r.t-z.t).total_seconds())>6*3600 for z in keep): keep.append(r)
        if len(keep)==n: break
    return pd.DataFrame(keep)
O={}
for nm,q in (('crypto',F[F.crypto]),('any',F)):
    for a in 'TE':
        x=top(q[q.who==a]); O[nm,a]=x; x.to_csv(f'pack/data/top10_moves_{"crypto_posts" if nm=="crypto" else "all_posts"}_{"trump" if a=="T" else "elon"}.csv',index=False); print('\n==',nm,a)
        for r in x.itertuples(): print(r.t.strftime('%Y-%m-%d %H:%M'),r.coin,f'{r.move60_pct:+.1f}% (5m {r.move5_pct:+.1f}, before {r.before60_pct:+.1f})|',r.text[:90].replace('\n',' '))
for a in 'TE':
    d=pd.read_parquet(f'trades_{a}.parquet'); print(d.columns.tolist()); 
    if 'side' in d: d['pnl']=d.ret
    b=np.r_[10000,d.gross.values[:-1]] if 'gross' in d else None; d['usd_nofee']=b*d.ret; w=d.sort_values('usd_nofee').head(12); 
    for r in w.itertuples(): print(a,r.t.strftime('%Y-%m-%d %H:%M'),r.coin,getattr(r,'side',''),f'{r.ret*100:+.2f}% ${r.usd_nofee:,.0f} |',r.why)
