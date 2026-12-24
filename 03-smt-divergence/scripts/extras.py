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
# 4. crystal ball
print('\n4. CRYSTAL BALL'); truth = []
for d in A:
    i, j = np.searchsorted(d['m'], [510, 960]); truth.append(np.sign(d['o'][min(j, len(d['m'])-1)] - d['o'][min(i, len(d['m'])-1)]))
truth = np.array(truth); rows = []
for k, x in tr.items():
    g = x[x.dir.values == truth[x.s.values]]; r, _ = compare(g, 7, 3000); w = x[x.dir.values == -truth[x.s.values]]
    rows.append(dict(setup=k, n_smt=r['n_smt'], smt_R=r['smt_R'], n_no=r['n_no'], no_R=r['no_R'], uplift=r['uplift'], lo=r['lo'], hi=r['hi'], p=r['p'], smt_usd=g.usd[g.smt].sum(), no_usd=g.usd[~g.smt].sum(), wrong_way_R=w.Rn.mean(), smt_share_right=(x.dir.values == truth[x.s.values])[x.smt.values].mean(), no_share_right=(x.dir.values == truth[x.s.values])[~x.smt.values].mean()))
t = pd.DataFrame(rows); print(t.round(4).to_string(index=False)); t.to_csv('results/crystal.csv', index=False)
# 5. hindsight
y = pd.concat([x[x.smt][['s', 'why', 'Rn']].assign(k=k) for k, x in tr.items()]); hit = y[y.why == 1].s.nunique(); print('\n5. HINDSIGHT: days with an SMT trade', y.s.nunique(), 'of', nd, '; days with at least one SMT trade that hit 2R:', hit, round(hit/nd, 4), '; of days with SMT', round(hit/y.s.nunique(), 4)); allsm = M.run(setup=1); res['smt_per_day'] = float(allsm[allsm.smt].groupby('s').size().sum()/nd); print('SMTs per killzone', res['smt_per_day'], '; days with none', nd - allsm[allsm.smt].s.nunique())
res['hind'] = dict(days=nd, with_smt=int(y.s.nunique()), hit=int(hit), all_smt_trades=len(y), all_smt_R=float(y.Rn.mean()))
# 6. mirror
print('\n6. MIRROR: trade ES, ask NQ'); t2, tr2, _, _ = cells(B, A, 'ES', 11); print(t2[['n_smt','n_no','win_smt','win_no','smt_R','no_R','uplift','lo','hi','p','holm','usd_smt','usd_no']].round(4).to_string()); t2.to_csv('results/mirror.csv')
# 7. money, one position at a time
print('\n7. MONEY, one position at a time'); rows = []; cur = {}
for k, x in tr.items():
    for nm, g in (('all', x), ('SMT', x[x.smt]), ('no SMT', x[~x.smt])):
        o = one_at_a_time(g.sort_values(['s', 't_in'], kind='stable')) if k != 'Silver Bullet' else g; day = o.groupby('s').usd.sum().reindex(range(nd), fill_value=0); eq = day.cumsum(); cur[(k, nm)] = eq.values
        rows.append(dict(setup=k, which=nm, n=len(o), win=(o.usd > 0).mean(), R=o.Rn.mean(), gross=o.gross.sum(), net=o.usd.sum(), sharpe=day.mean()/day.std()*252**.5, maxdd=(eq - eq.cummax()).min(), pf=o.usd[o.usd > 0].sum()/-o.usd[o.usd < 0].sum(), years_up=int((o.groupby(o.sess.dt.year).usd.sum() > 0).sum())))
t = pd.DataFrame(rows); print(t.round(3).to_string(index=False)); t.to_csv('results/money.csv', index=False); pickle.dump(dict(cur=cur, days=M.idx), open('data/curves.pkl', 'wb')); json.dump(res, open('results/extras.json', 'w'), indent=1)
