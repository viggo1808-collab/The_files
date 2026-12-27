"""Every version in the locked list, on NQ and ES"""
import sys, time, itertools; sys.path.insert(0, 'scripts'); from core import *
G = [dict(mmin=a, k=k, tol=t, maxd=m, entry=e, trail=s, tgt=g) for k, t, a, e, m, s, g in itertools.product((2, 3, 5), (.1, .2), (2, 3, 4), ('close', 'break', 'confirm'), (2., 3., 5.), (0, 1, 2), (0., 2., 3.))]
def run(M, v): v = dict(v); e = v.pop('entry'); return M.trades(type=1 if e == 'break' else 0, confirm=1 if e == 'confirm' else 0, **v)
def sweep(M): out = []; [out.append((len(x), x.usd.mean() if len(x) else np.nan, x.usd.std() if len(x) > 1 else np.nan)) for x in (run(M, v) for v in G)]; return np.array(out)
if __name__ == '__main__':
    assert len(G) == 1458; t = time.time(); T = pd.DataFrame(G)
    for i in ('nq', 'es'): r = sweep(Mkt(i)); T[i+'_n'], T[i+'_avg'] = r[:, 0], r[:, 1]; T[i+'_t'] = r[:, 1]/r[:, 2]*np.sqrt(r[:, 0]); print(i, round(time.time() - t), 's', flush=True)
    T.to_csv('results/grid.csv', index=False); pd.set_option('display.width', 250, 'display.max_columns', 40)
    for i in ('nq', 'es'): print(i, 'above zero:', (T[i+'_avg'] > 0).sum(), 'of 1458; t above 2:', (T[i+'_t'] > 2).sum(), '; median', round(T[i+'_avg'].median(), 1), '; main version rank', int((T[i+'_avg'] > T[(T.mmin == 3) & (T.k == 3) & (T.tol == .2) & (T.maxd == 3) & (T.entry == 'close') & (T.trail == 0) & (T.tgt == 0)][i+'_avg'].iloc[0]).sum() + 1)); print(T.sort_values(i+'_t', ascending=False).head(6).round(2).to_string(index=False))
    print('above zero on both:', ((T.nq_avg > 0) & (T.es_avg > 0)).sum(), '; same version correlation', round(T.nq_avg.corr(T.es_avg), 2))
    for c in ('mmin', 'k', 'tol', 'entry', 'maxd', 'trail', 'tgt'): print(T.groupby(c)[['nq_avg', 'es_avg']].mean().round(1).T.to_string())
