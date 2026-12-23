"""TEST 1 and the before/after, volume, by-year, minute-path and paper checks. Rules: RULES.md."""
import numpy as np,pandas as pd,json,os
from ev import *
A=pd.read_parquet('posts.parquet'); COINS=os.environ.get('COINS','BTC,ETH,DOGE').split(','); C={c:Coin(c) for c in COINS}; W=dict(FULL=FULL,H2H=H2H); out=dict(cells=[],diff=[])
def sel(a,s,w): d=A[(A.a==a)&(A.t>=W[w][0])&(A.t<=W[w][1])]; return d[d.crypto] if s=='crypto' else d
for w in W:
    for s in ('all','crypto'):
        for c in C:
            for k in (5,15,60,'pre','vol'):
                Bt={}
                for a in 'TE':
                    d=sel(a,s,w)
                    if np.isfinite(C[c].ex(d.t,k)).sum()<8: continue
                    r,b=cell(C[c],d.t,k); Bt[a]=(r,b); out['cells'].append(dict(win=w,set=s,coin=c,k=str(k),who=a,**r))
                if len(Bt)==2: D=Bt['T'][1]-Bt['E'][1]; out['diff'].append(dict(win=w,set=s,coin=c,k=str(k),T_minus_E=Bt['T'][0]['extra']-Bt['E'][0]['extra'],lo=np.quantile(D,.025),hi=np.quantile(D,.975)))
X=pd.DataFrame(out['cells']); 
for q in ('win','set'): pass
m=X[(X.coin=='BTC')&X.k.isin(['5','15','60'])].copy()
for w in W:   # Holm over the 12 main cells of a window
    i=m[m.win==w].sort_values('p').index; h=np.maximum.accumulate([min(1,X.p[j]*(len(i)-n)) for n,j in enumerate(i)]); X.loc[i,'holm']=h
S=[]
for w in W:
    for s in ('all','crypto'):
        for k in ('5','15','60'):
            g=X[(X.win==w)&(X.set==s)&(X.coin=='BTC')&(X.k==k)].set_index('who'); d=[z for z in out['diff'] if z['win']==w and z['set']==s and z['coin']=='BTC' and z['k']==k]
            if len(g)==2: S.append(dict(win=w,set=s,k=k,T=g.extra['T'],E=g.extra['E'],winner='Trump' if g.extra['T']>g.extra['E'] else 'Elon',close=bool(d[0]['lo']<0<d[0]['hi'])))
S=pd.DataFrame(S)
# by year, 15 min and 60 min
Y=[]
for c in C:
    for a in 'TE':
        for s in ('all','crypto'):
            d=sel(a,s,'FULL'); 
            for k in (15,60): x=pd.DataFrame(dict(y=d.t.dt.year.values,x=C[c].ex(d.t,k),b=C[c].base(d.t,k),r=C[c].raw(d.t,k))).dropna(); g=x.groupby('y').agg(n=('x','size'),extra=('x','mean'),normal=('b','mean'),signed=('r','mean')).reset_index(); Y+=[dict(coin=c,who=a,set=s,k=k,**z) for z in g.to_dict('records')]
# minute path: extra absolute distance from the entry price, -60..+120 minutes
P={}
for c in C:
    G=C[c]; OFF=[-60,-45,-30,-20,-15,-10,-5,-3,-2,-1,1,2,3,4,5,7,10,12,15,20,25,30,40,50,60,75,90,105,120]
    for h in OFF:
        r=np.full(G.n,np.nan)
        if h>0: r[:-h]=G.o[h:]/G.o[:-h]-1
        else: r[-h:]=G.o[-h:]/G.o[:h]-1            # move over the |h| minutes ending at the start of the post's minute
        G.R['z']=r; G._ex('z')
        for a in 'TE':
            for s in ('all','crypto'):
                for w in W:
                    d=sel(a,s,w); p=G.pos(d.t)+(1 if h>0 else 0); x=G.take(G.X['z'],p); sg=G.take(r,p); P.setdefault(f'{c}|{a}|{s}|{w}',[]).append((h,float(np.nanmean(x)) if np.isfinite(x).sum()>7 else None,float(np.nanmean(sg)) if np.isfinite(sg).sum()>7 else None))
# biggest moves
L=[]
for a in 'TE':
    d=sel(a,'all','FULL')
    for c in C:
        for k in (15,60): x=C[c].raw(d.t,k); q=pd.DataFrame(dict(id=d.id.values,t=d.t.values,txt=d.clean.values,crypto=d.crypto.values,who=a,coin=c,k=k,move=x,normal=C[c].base(d.t,k),pre=C[c].raw(d.t,'pre'))).dropna(subset=['move']); L.append(q.reindex(q.move.abs().nlargest(60).index))
L=pd.concat(L)
# paper: Elon's Dogecoin posts, Apr 2019 to Jul 2021, signed returns
Pp={}
d=A[(A.a=='E')&A.crypto&(A.t>='2019-04-01')&(A.t<'2021-08-01')]; dg=d[d.clean.str.contains(r'\bdoge(?:coin)?\b',case=False)]; bt=d[d.clean.str.contains(r'bitcoin|\bbtc\b',case=False)]
for nm,z,c in [q for q in (('doge posts on DOGE',dg,'DOGE'),('bitcoin posts on BTC',bt,'BTC')) if q[2] in C]:
    for k in (5,15,60): x=C[c].raw(z.t,k); x=x[np.isfinite(x)]; Pp[f'{nm} {k}m']=dict(n=len(x),mean=float(x.mean()),median=float(np.median(x)),up=float((x>0).mean()),t=float(x.mean()/x.std(ddof=1)*np.sqrt(len(x))))
o=A[A.clean.str.fullmatch(r'One word: Doge')]; Pp['One word: Doge']={str(k):float(C['DOGE'].raw(o.t,k)[0]) for k in H} if len(o) and 'DOGE' in C else None
json.dump(dict(cells=X.to_dict('records'),diff=out['diff'],score=S.to_dict('records'),year=Y,path=P,paper=Pp),open(os.environ.get('OUT1','res1.json'),'w'),default=float); L.to_parquet('big.parquet')
if __name__=='__main__':
    pd.set_option('display.width',220); f=lambda v:f'{v*1e4:.2f}'
    print(S.assign(T=S['T'].map(f),E=S['E'].map(f)).to_string()); 
    for w in W: print(w); q=X[(X.win==w)]; print(q.assign(extra=q.extra.map(f),normal=q.normal.map(f),lo=q.lo.map(f),hi=q.hi.map(f),fake95=q.fake95.map(f))[['set','coin','k','who','n','extra','lo','hi','normal','ratio','p','holm']].round(3).to_string(index=False))
    print(json.dumps(Pp,indent=0))
