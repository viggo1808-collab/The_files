"""Planned extras from RULES.md."""
import sys, json; sys.path.insert(0, 'scripts'); from main import *
pd.set_option('display.width', 250, 'display.max_columns', 40); res = {}
A, B = load(); M = Market(A, B); P0 = pickle.load(open('data/main.pkl', 'rb')); tr = P0['trades']; nd = len(A)
def boot(x, v, y, z, nb=10000, seed=3):
    rng = np.random.default_rng(seed); u, inv = np.unique(x['s'].values, return_inverse=True); D = len(u); a = x[v].values.astype(float)
    s1, n1, s0, n0 = [np.bincount(inv, w, D) for w in (a*y, y*1., a*z, z*1.)]; W = np.array([np.bincount(rng.integers(0, D, D), minlength=D) for _ in range(nb)]); d = (W@s1)/(W@n1) - (W@s0)/(W@n0)
    return a[y].mean(), a[z].mean(), *np.percentile(d, [2.5, 97.5])
# 1. does it mark the turn
print('\n1. THE TURN (move toward the SMT side, in average 5-minute ranges)')
rows = []
for nm, kw in {'killzone': {}, 'all day': dict(W0=-300, W1=900)}.items():
    x = M.run(setup=1, **kw); x = x[x.state.isin([1, 2, 3])].copy()
    for f in (15, 30, 60, 120): x[f'm{f}'] = x[f'f{f}'] / x['atr']
    for v in ('m15', 'm30', 'm60', 'm120', 'surv'):
        g = x[x[v].notna()]; a, b, lo, hi = boot(g, v, g.smt.values, (~g.smt).values, 3000); rows.append(dict(where=nm, what=v, smt=a, agree=b, diff=a-b, lo=lo, hi=hi, n_smt=int(g.smt.sum()), n_agree=int((~g.smt).sum()), right_smt=(g[v][g.smt] > 0).mean(), right_agree=(g[v][~g.smt] > 0).mean()))
t = pd.DataFrame(rows); print(t.round(4).to_string(index=False)); t.to_csv('results/turn.csv', index=False)
# 2. which one lies
print('\n2. WHICH ONE LIES (net R)'); rows = []
for k, x in tr.items():
    if k == 'Silver Bullet': continue
    n, e = (x.state == 1).values, (x.state == 2).values; r, _ = compare(x, 5, 3000, yes=n, no=e); rows.append(dict(setup=k, nq_took_n=n.sum(), nq_took_R=r['smt_R'], es_took_n=e.sum(), es_took_R=r['no_R'], diff=r['uplift'], lo=r['lo'], hi=r['hi']))
t = pd.DataFrame(rows); print(t.round(4).to_string(index=False)); t.to_csv('results/liar.csv', index=False)
# 3. ladder
print('\n3. THE LADDER'); bias = np.array([np.nan] + [np.sign(d['c'][-1] - d['o'][0]) for d in A[:-1]]); rows = []
for s in (2, 3):
    a = filled(M.run(setup=s, W0=-300, W1=900)); k = filled(M.run(setup=s)); st = [('every one, all day', a), ('+ killzone', k), ('+ sweep', k[k.state.isin([1, 2, 3])])]
    st.append(('+ SMT', k[k.smt])); st.append(('+ key level', k[k.smt & (k.key == 1)])); z = st[-1][1]; st.append(('+ daily bias', z[z.dir.values == bias[z.s.values]]))
    for nm, x in st: o = one_at_a_time(x); rows.append(dict(setup=NAMES[s], step=nm, n=len(x), per_year=len(x)/13.5, win=(x.usd > 0).mean(), R=x.Rn.mean(), se=x.groupby('s').Rn.sum().std()*np.sqrt(x.s.nunique())/len(x), usd=x.usd.sum(), usd_one=o.usd.sum(), n_one=len(o)))
t = pd.DataFrame(rows); print(t.round(4).to_string(index=False)); t.to_csv('results/ladder.csv', index=False)
