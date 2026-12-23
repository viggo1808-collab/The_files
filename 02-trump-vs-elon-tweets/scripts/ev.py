"""Event-study engine. Rules: RULES.md."""
import numpy as np,pandas as pd
from px import build
H=(5,15,60); USE=dict(BTC='2015-07-01',ETH='2017-01-01',DOGE='2019-07-05'); FULL=(pd.Timestamp('2015-07-01'),pd.Timestamp('2026-12-22 22:00')); H2H=(pd.Timestamp('2022-02-14 15:54'),pd.Timestamp('2026-12-22 22:00'))
class Coin:
    def __init__(s,c,g=None):
        g=build(c) if g is None else g; s.name=c; s.t0=g.index[0]; s.o=g.o.values; s.v=g.v.values; s.n=len(g); ix=g.index; s.g=((ix.year.values-2010)*12+ix.month.values)*24+ix.hour.values; s.ok=np.asarray(ix>=pd.Timestamp(USE.get(c,'2000'))); s.ix=ix; s.R={}; s.X={}; s.B={}
        for h in H: s._mk(h)
        r=np.full(s.n,np.nan); r[60:]=s.o[60:]/s.o[:-60]-1; s.R['pre']=r; s._ex('pre')          # 60 min up to the start of the post's minute
        v=np.concatenate([[0],np.cumsum(s.v)]); z=np.full(s.n,np.nan); z[:-60]=(v[60:]-v[:-60])[:s.n-60]; s.R['vol']=z; s._ex('vol')
    def _mk(s,h): r=np.full(s.n,np.nan); r[:-h]=s.o[h:]/s.o[:-h]-1; s.R[h]=r; s._ex(h)
    def _ex(s,k):
        a=np.abs(s.R[k]).copy(); a[~s.ok]=np.nan; f=np.isfinite(a); S=np.bincount(s.g[f],a[f],s.g.max()+1); N=np.bincount(s.g[f],minlength=s.g.max()+1); m=np.where(N>=300,S/np.maximum(N,1),np.nan); s.B[k]=m[s.g]; s.X[k]=a-s.B[k]
    def pos(s,t): return ((pd.DatetimeIndex(t).floor('min')-s.t0)//pd.Timedelta('1min')).values.astype(np.int64)
    def take(s,A,i): i=np.asarray(i); q=np.full(i.shape,np.nan); k=(i>=0)&(i<s.n); q[k]=A[i[k]]; return q
    def ex(s,t,k,shift=0): p=s.pos(t)+shift; return s.take(s.X[k],p if k=='pre' else p+1)
    def raw(s,t,k): p=s.pos(t); return s.take(s.R[k],p if k=='pre' else p+1)
    def base(s,t,k): p=s.pos(t); return s.take(s.B[k],p if k=='pre' else p+1)
def boot(x,day,n=2000,seed=1):
    f=np.isfinite(x); x=x[f]; u,d=np.unique(np.asarray(day)[f],return_inverse=True); S=np.bincount(d,x); N=np.bincount(d); r=np.random.default_rng(seed); w=r.multinomial(len(u),np.ones(len(u))/len(u),n); return (w@S)/(w@N)
def placebo(c,t,k,n=1000,seed=7,week=False):
    r=np.random.default_rng(seed); D=np.r_[-180:0,1:181]; D=D[D%7==0] if week else D; q=r.choice(D,n); u={d:np.nanmean(c.ex(t,k,int(d)*1440)) for d in np.unique(q)}; return np.array([u[d] for d in q])
def cell(c,t,k):
    x=c.ex(t,k); f=np.isfinite(x); b=boot(x,pd.DatetimeIndex(t).floor('D').values); P=placebo(c,t,k); m=np.nanmean(x); B=np.nanmean(c.base(t,k)); return dict(n=int(f.sum()),extra=m,normal=B,ratio=m/B,lo=np.quantile(b,.025),hi=np.quantile(b,.975),p=(1+(P>=m).sum())/(len(P)+1),fake_med=np.median(P),fake95=np.quantile(P,.95)),b
if __name__=='__main__':   # self-test on made-up prices with a planted effect
    r=np.random.default_rng(0); N=60*24*400; i=pd.date_range('2024-01-01',periods=N,freq='min'); s=r.normal(0,5e-4,N); ev=np.sort(r.choice(np.arange(5000,N-5000),1500,False)); s2=s.copy(); s2[ev+1]+=r.choice([-1,1],1500)*.004; p=100*np.exp(np.cumsum(s2)); g=pd.DataFrame(dict(o=np.r_[100,p[:-1]],v=1.),index=i); c=Coin('X',g); t=i[ev]+pd.Timedelta('23s'); 
    for k in (5,15,60,'pre'): print(k,{a:round(float(b),6) for a,b in cell(c,t,k)[0].items()})
    t=i[np.sort(r.choice(np.arange(5000,N-5000),1500,False))]; print('no effect',{a:round(float(b),6) for a,b in cell(c,t,15)[0].items()})
