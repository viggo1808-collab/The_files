"""Everything the script quotes, at $1,000 risk per trade on a $100K account."""
import sys, json; sys.path.insert(0, 'scripts'); from propacct import *
from bughunt import by_signal
pd.set_option('display.width', 250, 'display.max_columns', 40); A, B = load(); nd = len(A); M = Market(A, B); Mx = Market(B, A); tr = pickle.load(open('data/main.pkl', 'rb'))['trades']; out = {}
def pr(x, inst='NQ'): x = x.copy(); x['mkt'] = x['mkt'] if 'mkt' in x else False; x['p'], x['n'] = prop_usd(x, inst); return x[x.n > 0]
print('--- with/without, luck check on prop dollars'); r_ = []
for k, x in tr.items():
    x = pr(x); x['Rn'] = x.p/1000; r, nul = compare(x, 1); r_.append(dict(setup=k, smt=r['smt_R']*1000, no=r['no_R']*1000, diff=r['uplift']*1000, lo=r['lo']*1000, hi=r['hi']*1000, p=r['p'], random_beats=(nul > r['uplift']).mean()))
t = pd.DataFrame(r_); t['holm'] = holm(t.p.values); print(t.round(3).to_string(index=False)); t.to_csv('results/prop_main.csv', index=False)
print('--- ladder'); bias = np.array([np.nan] + [np.sign(d['c'][-1] - d['o'][0]) for d in A[:-1]]); rows = []
for s in (2, 3):
    a = pr(filled(M.run(setup=s, W0=-300, W1=900))); k = pr(filled(M.run(setup=s))); st = [('every one', a), ('+ killzone', k), ('+ sweep', k[k.state.isin([1, 2, 3])]), ('+ SMT', k[k.smt]), ('+ key level', k[k.smt & (k.key == 1)])]; z = st[-1][1]; st.append(('+ bias', z[z.dir.values == bias[z.s.values]]))
    for nm, x in st: o = one_at_a_time(x); rows.append(dict(setup=NAMES[s], step=nm, n=len(x), per_year=len(x)/13.52, avg=x.p.mean(), se=x.groupby('s').p.sum().std()*np.sqrt(x.s.nunique())/len(x), win=(x.p > 0).mean(), n1=len(o), avg1=o.p.mean(), total1=o.p.sum(), pass_rate=rates(o)['pass_rate']))
t = pd.DataFrame(rows); print(t.round(3).to_string(index=False)); t.to_csv('results/prop_ladder.csv', index=False); z = t.iloc[-1]; print('years to +10%:', 10000/z.avg/z.per_year, 'trades', 10000/z.avg, ' years to prove:', (1.96*z.se/z.avg)**2*z.n/z.per_year)
print('--- crystal ball'); truth = []
for d in A: i, j = np.searchsorted(d['m'], [510, 960]); truth.append(np.sign(d['o'][min(j, len(d['m'])-1)] - d['o'][min(i, len(d['m'])-1)]))
truth = np.array(truth)
for k, x in tr.items(): g = pr(x); g = g[g.dir.values == truth[g.s.values]]; print(f"{k:15s} with SMT {g.p[g.smt].mean():8.1f}  without {g.p[~g.smt].mean():8.1f}   pass rate {rates(one_at_a_time(g[g.smt]))['pass_rate']:.3f} {rates(one_at_a_time(g[~g.smt]))['pass_rate']:.3f}")
print('--- the bug'); x = pr(filled(M.run(setup=2, W0=-300, W1=900))); a = by_signal(x); b = one_at_a_time(x); day = lambda o: o.groupby('s').p.sum().reindex(range(nd), fill_value=0)
for nm, o in (('wrong sort', a), ('right sort', b)): d = day(o); y = o.groupby(o.sess.dt.year).p.sum(); print(nm, len(o), 'total', round(o.p.sum()), 'avg', round(o.p.mean(), 1), 'sharpe', round(d.mean()/d.std()*252**.5, 2), 'years up', (y > 0).sum(), 'win', round((o.p > 0).mean(), 3), rates(o))
pickle.dump(dict(bug=day(a).cumsum().values, fixed=day(b).cumsum().values), open('data/bug_prop.pkl', 'wb'))
print('--- the best of 972'); base = dict(setup=4, tf=5, n=3, R=3., W0=120, W1=300, X=600)
for nm, mk, i in (('NQ', M, 'NQ'), ('ES', Mx, 'ES')): x = filled(mk.run(**base), i); o = one_at_a_time(pr(x[x.smt], i)); one = o.usd.sum(); print(nm, len(o), 'one contract', one, '1% risk', round(o.p.sum()), 'avg', round(o.p.mean(), 1), {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rates(o).items()})
print('--- money curves'); K = pickle.load(open('data/prop.pkl', 'rb')); tot = {k: v.p.sum() for k, v in K.items() if k[1] == 'SMT'}; print(tot, sum(tot.values()))
