"""Nine kill tests on the best SMT version of the 972 (highest Sharpe, at least 200 trades). Survives = still makes money every time."""
import sys, json; sys.path.insert(0, 'scripts'); from main import *
from scipy import stats as ss
A, B = load(); M = Market(A, B); Mx = Market(B, A); nd = len(A); g = pd.read_csv('results/grid.csv'); b = g[g.n_acc >= 200].sort_values('sharpe', ascending=False).iloc[0]; print(b.to_dict())
S = {v: k for k, v in NAMES.items()}[b.setup]; WIN = {'8:30-11:00': (510, 660, 960), '9:30-15:00': (570, 900, 960), '2:00-5:00': (120, 300, 600)}; W0, W1, X = WIN[b.window]
base = dict(setup=S, tf=int(b.tf), n=int(b.n), R=float(b.R), W0=W0, W1=W1, X=X, mid=int(b.entry == 'middle'))
def go(inst='NQ', mk=M, ck={}, **kw):
    q = dict(base); q.update(kw); x = filled(mk.run(**q), inst, **ck); o = one_at_a_time(x[x.smt]); d = o.groupby('s').usd.sum().reindex(range(nd), fill_value=0); return o, float(o.usd.sum()), d
o, net0, day = go(); print('base', len(o), net0, 'win', (o.usd > 0).mean(), 'R', o.Rn.mean(), 'maxdd', (day.cumsum() - day.cumsum().cummax()).min()); T = {}
T['double costs'] = [go(ck=dict(fee_mult=2, slip=2, slip_limit=1))[1]]; T['micros'] = [go('MNQ')[1]]; T['one bar late'] = [go(delay=1)[1]]
T['move the target'] = [go(R=base['R']*f)[1] for f in (.75, .9, 1.1, 1.25)]; T['chart 4 or 6 minutes'] = [go(tf=4)[1], go(tf=6)[1]]; T['window 10 min earlier / later'] = [go(W0=W0-10, W1=W1-10)[1], go(W0=W0+10, W1=W1+10)[1]]
u = o.usd.sort_values(ascending=False); T['drop best 5% of trades'] = [float(u.iloc[int(np.ceil(.05*len(u))):].sum())]; T['same rules on ES'] = [go('ES', Mx)[1]]
sr = day.mean()/day.std(); sk, ku = ss.skew(day), ss.kurtosis(day, fisher=False); v = (g.sharpe/252**.5).var(ddof=1); N = len(g); e = .5772156649; em = v**.5*((1-e)*ss.norm.ppf(1-1/N) + e*ss.norm.ppf(1-1/(N*np.e))); dsr = ss.norm.cdf((sr-em)*np.sqrt(nd-1)/np.sqrt(1-sk*sr+(ku-1)/4*sr**2))
ok = {k: all(z > 0 for z in v) for k, v in T.items()}; ok[f'luck of {N} tries'] = dsr > .95; T[f'luck of {N} tries'] = [dsr]
for k in T: print('SURVIVES' if ok[k] else 'FAILS   ', k, [round(z, 3) for z in T[k]])
print(sum(ok.values()), 'of', len(ok)); yr = o.groupby(o.sess.dt.year).usd.sum(); print(yr.to_dict()); print('expected best Sharpe from luck alone', em*252**.5)
json.dump(dict(best=b.to_dict(), net=net0, n=len(o), tests={k: dict(ok=bool(ok[k]), vals=T[k]) for k in T}, years=yr.to_dict()), open('results/kill.json', 'w'), indent=1, default=str)
