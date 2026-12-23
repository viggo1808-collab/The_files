"""TEST 2: bot battle. Rules: RULES.md."""
import numpy as np,pandas as pd,json
from ev import *
FEE=.001; r=pd.read_parquet('bot/labels_all.parquet'); A=pd.read_parquet('own_ids.parquet'); r=r[r.id.isin(A.id)].copy(); import os; COINS=os.environ.get('COINS','BTC,ETH,DOGE').split(','); C={c:Coin(c) for c in COINS}; C.setdefault('ETH',C['BTC']); S0=pd.Timestamp('2019-07-05'); S1=pd.Timestamp('2026-12-22 22:00')
def coin(x):
    import re
    y=re.sub(r'@\w+','',x); return 'DOGE' if re.search(r'\bdogecoin\b|\$doge\b',y,re.I) else 'DOGE?' if re.search(r'\bdoge\b',y,re.I) else 'ETH' if re.search(r'\bethereum\b|\beth\b|\$eth\b',y,re.I) else 'BTC'
r['coin']=r.txt.map(coin); r.loc[(r.coin=='DOGE?')&(r.t<'2024-08-19'),'coin']='DOGE'; r.loc[r.coin=='DOGE?','coin']='BTC'
def run(d):
    d=d.sort_values('t'); free=pd.Timestamp('2000'); T=[]
    for z in d.itertuples():
        e=z.t.floor('min')+pd.Timedelta('1min')
        if e<free: continue
        g=C[z.coin]; q=g.pos([z.t])[0]+1; m=g.take(g.R[60],[q])[0]
        if not np.isfinite(m): continue
        T.append((z.n,z.t,e,z.coin,z.side,m,m if z.side=='B' else -m)); free=e+pd.Timedelta('60min')
    return pd.DataFrame(T,columns=['n','t','entry','coin','side','move','ret'])
r=r.reset_index().rename(columns={'index':'n'}) if 'n' not in r.columns else r
def eq(x,fee): return 10000*np.cumprod((1+x)*(1-fee)**2)
O={}; TR={}
for a in 'TE':
    d=run(r[r.a==a]); d=d.merge(r[['n','txt','why','guess','a']],on='n'); d['gross']=eq(d.ret.values,0); d['net']=eq(d.ret.values,FEE); TR[a]=d; g=np.random.default_rng(11); sg=g.choice([-1,1],(1000,len(d))); mv=d.move.values; fg=10000*np.exp(np.log1p(sg*mv).sum(1)); 
    w=(d.ret>0).mean(); O[a]=dict(trades=len(d),span=[str(d.t.min()),str(d.t.max())],win=float(w),win_se=float(np.sqrt(.25/len(d))),mean_bp=float(d.ret.mean()*1e4),t=float(d.ret.mean()/d.ret.std(ddof=1)*np.sqrt(len(d))),gross=float(d.gross.iloc[-1]),net=float(d.net.iloc[-1]),low_gross=float(d.gross.min()),low_net=float(d.net.min()),coinflip_median=float(np.median(fg)),beats_coinflips=float((d.gross.iloc[-1]>fg).mean()),by_coin=d.groupby('coin').ret.agg(['size','mean']).to_dict('index'),knew=float((d.guess==d.a).mean()),buys=float((d.side=='B').mean()),fees_paid=len(d)*2*FEE)
# random bot
n=int(round((len(TR['T'])+len(TR['E']))/2)); g=np.random.default_rng(3); B=C['BTC']; i0=(S0-B.t0)//pd.Timedelta('1min'); i1=(S1-B.t0)//pd.Timedelta('1min'); fin=[]; cur=[]; grid=np.linspace(0,1,261)
for k in range(1000):
    M=i1-i0-60*n; p=np.sort(g.integers(0,M,n))+np.arange(n)*60+i0; m=B.R[60][p]; m=np.nan_to_num(m); x=m*g.choice([-1,1],n); e=eq(x,0); en=eq(x,FEE); fin.append((e[-1],en[-1])); cur.append(np.interp(grid,(p-i0)/(i1-i0),e))
fin=np.array(fin); med=np.argsort(fin[:,0])[500]; O['R']=dict(trades=n,gross_med=float(np.median(fin[:,0])),net_med=float(np.median(fin[:,1])),q05=float(np.quantile(fin[:,0],.05)),q95=float(np.quantile(fin[:,0],.95)),beat_T=float((fin[:,0]>O['T']['gross']).mean()),beat_E=float((fin[:,0]>O['E']['gross']).mean()))
cur=np.array(cur); W=pd.date_range(S0,S1,periods=261); J=dict(week=[str(x)[:10] for x in W],rand_med=np.median(cur,0).tolist(),rand_lo=np.quantile(cur,.05,0).tolist(),rand_hi=np.quantile(cur,.95,0).tolist())
for a in 'TE':
    d=TR[a]; k=np.searchsorted((d.entry+pd.Timedelta('60min')).values,W.values,'right')
    for f in ('gross','net'): J[a+'_'+f]=np.r_[10000,d[f].values][k].tolist()
json.dump(dict(sum=O,curve=J),open('res2.json','w'),default=float); TR['T'].to_parquet('trades_T.parquet'); TR['E'].to_parquet('trades_E.parquet')
if __name__=='__main__': print(json.dumps(O,indent=1,default=float))
