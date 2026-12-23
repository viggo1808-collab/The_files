"""1-minute price frames on a full UTC minute grid. open/close/volume, forward fill at most 5 minutes."""
import numpy as np,pandas as pd,glob,zipfile,io,os
D='px/'
def cb(c):
    x=np.concatenate([np.load(f) for f in sorted(glob.glob(f'{D}cb/{c}_*.npy'))]); x=x[np.unique(x[:,0],return_index=True)[1]]
    return pd.DataFrame(dict(o=x[:,3],h=x[:,2],l=x[:,1],c=x[:,4],v=x[:,5]),index=pd.to_datetime(x[:,0],unit='s'))
def bn():
    L=[]
    for f in sorted(glob.glob(D+'bn/*.zip')):
        z=zipfile.ZipFile(f); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=range(6)); d=d[pd.to_numeric(d[0],errors='coerce').notna()].astype(float); L.append(pd.DataFrame(dict(o=d[1].values,h=d[2].values,l=d[3].values,c=d[4].values,v=d[5].values),index=pd.to_datetime(d[0].values,unit='ms')))
    return pd.concat(L)
def build(c):
    p=f'{D}{c}.parquet'
    if os.path.exists(p): return pd.read_parquet(p)
    d=cb(c); d['src']='coinbase'
    if c=='DOGE': b=bn(); b=b[b.index<d.index[0]]; b['src']='binance'; d=pd.concat([b,d])
    d=d[~d.index.duplicated()].sort_index();
    m=d.o.rolling(11,center=True,min_periods=3).median(); bad=((d.o/m-1).abs()>.5)|((d.c/m-1).abs()>.5); print(c,'broken prints removed:',[(str(i)[:16],float(a),float(b)) for i,a,b in zip(d.index[bad],d.o[bad],d.c[bad])][:12]); d=d[~bad]
    i=pd.date_range(d.index[0],d.index[-1],freq='min'); g=d.reindex(i); g['real']=g.o.notna(); g['c']=g.c.ffill(limit=5); 
    for k in 'ohl': g[k]=g[k].fillna(g.c)
    g['v']=g.v.fillna(0); g['src']=g.src.ffill(); g.to_parquet(p); return g
if __name__=='__main__':
    for c in ('BTC','ETH','DOGE'):
        g=build(c); print(c,g.index[0],g.index[-1],len(g),'real share by year',g.real.groupby(g.index.year).mean().round(3).to_dict(),'usable',g.o.notna().groupby(g.index.year).mean().round(3).to_dict()); r=np.log(g.c).diff(); print('  biggest 1m moves',(np.exp(r.abs().nlargest(4))-1).round(3).to_dict())
