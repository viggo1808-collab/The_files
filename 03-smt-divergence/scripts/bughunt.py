import sys; sys.path.insert(0,'scripts'); from main import *
def by_signal(x):   # the bug, kept on purpose
    keep=[]; s0,busy=-1,-9999
    for i,(s,p,q) in enumerate(zip(x['s'].values,x['t_in'].values,x['t_out'].values)):
        if s!=s0: s0,busy=s,-9999
        if p>busy: keep.append(i); busy=q
    return x.iloc[keep]
if __name__=="__main__":
    A,B=load(); M=Market(A,B); x=filled(M.run(setup=2,W0=-300,W1=900))
    print('sum of every setup', len(x), x.usd.sum(), x.Rn.mean())
    a=by_signal(x); b=one_at_a_time(x.sort_values(['s','t_in'],kind='stable'))
    print('ordered by SIGNAL time', len(a), a.usd.sum(), a.Rn.mean(), (a.usd>0).mean()); print('ordered by FILL time  ', len(b), b.usd.sum(), b.Rn.mean(), (b.usd>0).mean())
    day=lambda o:o.groupby('s').usd.sum().reindex(range(len(A)),fill_value=0); sh=lambda d:d.mean()/d.std()*252**.5
    print('sharpe', sh(day(a)), sh(day(b)))
    # is a kept trade skipping an earlier fill?
    k=x.sort_values(['s','sig','dir']); g=k.groupby('s').t_in; print('fills out of signal order:', (g.diff()<0).mean())
    pickle.dump(dict(bug=day(a).cumsum().values, fixed=day(b).cumsum().values), open('data/bug.pkl','wb'))
