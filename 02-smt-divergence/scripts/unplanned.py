"""EXTRA, NOT PLANNED. Looked at after the main results; explains them, proves nothing new."""
import sys; sys.path.insert(0, 'scripts'); from main import *
A, B = load(); M = Market(A, B); Mx = Market(B, A); nd = len(A); tr = pickle.load(open('data/main.pkl', 'rb'))['trades']
print('A. Is the "high holds" gap just distance? high survives the next hour, by distance from price to the high (in average ranges), killzone')
x = M.run(setup=1); x = x[x.state.isin([1, 2, 3]) & x.f15.notna() & (x.why >= 0)].copy(); x['dist'] = (x.risk - .25) / x.atr; x['q'] = pd.qcut(x.dist, 5); t = x.groupby(['q', 'smt'], observed=True).surv.agg(['mean', 'size']).unstack(); print(t.round(3).to_string()); print('median distance', x.groupby('smt').dist.median().round(2).to_dict())
w = x.groupby('q', observed=True).size(); m = t['mean']; print('gap raw', x[x.smt].surv.mean() - x[~x.smt].surv.mean(), ' gap at equal distance', ((m[True] - m[False]) * w).sum()/w.sum())
print('B. Silver Bullet: how often does a random filter of the same size do at least as well in dollars?'); s = tr['Silver Bullet']; rng = np.random.default_rng(5); y = s.smt.values; yr = s.sess.dt.year.values; u = s.usd.values; bl = [np.nonzero(yr == q)[0] for q in np.unique(yr)]; z = np.array([sum(u[b][np.roll(y[b], rng.integers(len(b)))].sum() for b in bl) for _ in range(10000)]); print('SMT', u[y].sum(), 'random median', np.median(z), 'share at least as good', (z >= u[y].sum()).mean())
print('C. Who lies, ES traded'); 
for k in range(1, 6):
    q = filled(Mx.run(setup=k), 'ES'); r, _ = compare(q, 5, 2000, yes=(q.state == 1).values, no=(q.state == 2).values); print(NAMES[k], 'traded market took it', r['n_smt'], round(r['smt_R'], 3), '| other one took it', r['n_no'], round(r['no_R'], 3), 'diff', round(r['uplift'], 3), round(r['lo'], 3), round(r['hi'], 3))
print('D. Wider window 9:30-15:00, 5 min, locked settings: uplift vs all, vs AGREE')
for k in range(1, 6):
    q = filled(M.run(setup=k, W0=570, W1=900)); q = q[q.state != 0] if k == 1 else q; r, _ = compare(q, 5, 5000); r2, _ = compare(q, 5, 5000, no=(q.state == 3).values); print(NAMES[k], r['n_smt'], r['n_no'], 'SMT', round(r['smt_R'], 3), 'without', round(r['no_R'], 3), 'uplift', round(r['uplift'], 3), (round(r['lo'], 3), round(r['hi'], 3)), 'p', round(r['p'], 4), '| vs agree', round(r2['uplift'], 3), 'p', round(r2['p'], 4))
print('E. Limit orders need price to trade 1 tick THROUGH: uplift in the locked cells')
for k in range(2, 6): q = filled(M.run(setup=k, through=1)); print(NAMES[k], 'SMT', round(q.Rn[q.smt].mean(), 3), 'without', round(q.Rn[~q.smt].mean(), 3))
print('F. per year uplift, FVG and inversion FVG')
for k in ('FVG', 'Inversion FVG'): q = tr[k]; e = q.groupby([q.sess.dt.year, 'smt']).Rn.mean().unstack(); print(k, (e[True] - e[False]).round(2).to_dict(), 'years better', int((e[True] > e[False]).sum()))
print('G. costs per setup, SMT trades: gross R and net R'); 
for k, q in tr.items(): v = q[q.smt]; pv = 20.; print(k, 'gross $', round(v.gross.sum()), 'net $', round(v.usd.sum()), 'gross R', round((v.gross/(v.risk*pv)).mean(), 3), 'median risk pts', v.risk.median())
