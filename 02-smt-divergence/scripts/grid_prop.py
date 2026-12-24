"""972 versions. In how many does SMT help, and what does the best SMT version survive?"""
import sys, json, itertools; sys.path.insert(0, 'scripts'); from main import *
from scipy import stats as ss
from propacct import prop_usd
def PU(x): x = x.copy(); x['p'], x['n'] = prop_usd(x); x = one_at_a_time(x[x.n > 0]); return x.p.sum()
A, B = load(); M = Market(A, B); nd = len(A); WIN = {'8:30-11:00': (510, 660, 960), '9:30-15:00': (570, 900, 960), '2:00-5:00': (120, 300, 600)}; rows = []
def account(x): o = one_at_a_time(x.sort_values(['s', 't_in'], kind='stable')); return o, o.groupby('s').usd.sum().reindex(range(nd), fill_value=0)
def tdiff(x):
    y = x.smt.values; r = x.Rn.values; g = x.s.values; up = r[y].mean() - r[~y].mean(); e = np.where(y, (r - r[y].mean())/y.sum(), -(r - r[~y].mean())/(~y).sum()); return up, up/np.sqrt((np.bincount(g, e)**2).sum())
for s, tf, n, R, (w, (W0, W1, X)), mid in itertools.product(range(1, 6), (1, 3, 5, 15), (2, 3, 5), (1., 2., 3.), WIN.items(), (0, 1)):
    if s == 1 and mid: continue
    x = filled(M.run(setup=s, tf=tf, n=n, R=R, W0=W0, W1=W1, X=X, mid=mid)); x = x[x.state != 0] if s == 1 else x; up, t = tdiff(x); o, day = account(x[x.smt]); o2, d2 = account(x[~x.smt])
    rows.append(dict(prop=PU(x[x.smt]), prop_no=PU(x[~x.smt]), setup=NAMES[s], tf=tf, n=n, R=R, window=w, entry='middle' if mid else 'edge', n_smt=int(x.smt.sum()), n_no=int((~x.smt).sum()), smt_R=x.Rn[x.smt].mean(), no_R=x.Rn[~x.smt].mean(), uplift=up, t=t, n_acc=len(o), net=o.usd.sum(), sharpe=day.mean()/day.std()*252**.5, net_no=o2.usd.sum(), sharpe_no=d2.mean()/d2.std()*252**.5))
g = pd.DataFrame(rows); g.to_csv('results/grid_prop.csv', index=False); print(len(g), 'versions')
print('SMT better in', (g.uplift > 0).sum(), 'worse in', (g.uplift <= 0).sum(), '| t>1.96:', (g.t > 1.96).sum(), ' t<-1.96:', (g.t < -1.96).sum(), '| best t', g.t.max(), 'worst t', g.t.min())
print('SMT version makes money in', (g.net > 0).sum(), '; no-SMT version makes money in', (g.net_no > 0).sum(), '; mean uplift', g.uplift.mean(), 'median', g.uplift.median())
for c in ('setup', 'tf', 'window', 'entry', 'n', 'R'): print(g.groupby(c).agg(versions=('uplift', 'size'), helps=('uplift', lambda v: (v > 0).mean()), uplift=('uplift', 'mean'), money=('net', lambda v: (v > 0).mean()), money_no=('net_no', lambda v: (v > 0).mean())).round(3).to_string())
print(g[g.n_acc >= 200].sort_values('sharpe', ascending=False).head(8).round(3).to_string()); print(g.sort_values('t').head(5).round(3).to_string()); print(g.sort_values('t').tail(5).round(3).to_string())
