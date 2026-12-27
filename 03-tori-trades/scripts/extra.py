"""Added after the locked plan, labelled as such: every version on reshuffled charts, and a chart with a real trend planted in it."""
import sys; sys.path.insert(0, 'scripts'); from core import *; from main import shuffled; from grid import sweep
from multiprocessing import Pool
def one(a):
    i, seed = a; r = sweep(shuffled(Mkt(i), np.random.default_rng(seed))); t = r[:, 1]/r[:, 2]*np.sqrt(r[:, 0]); return i, seed, int((r[:, 1] > 0).sum()), int((t[r[:, 0] >= 10] > 2).sum()), float(np.nanmax(t[r[:, 0] >= 10])), float(np.nanmedian(r[:, 1]))
def planted(M, g, size=.15, keep=60):
    """reshuffled chart plus hidden trends: a steady push that flips direction every 60 bars on average"""
    Z = shuffled(M, g); d = Z.d; b = d['4h']; n = Z.n; side = np.cumprod(np.where(g.random(n) < 1/keep, -1, 1)); a = pd.Series(Z.a).bfill().values; step = side*a*size
    ln = b['en'] - b['st']; base = np.r_[0, np.cumsum(step)[:-1]]; bar = np.repeat(np.arange(n), ln); fr = (np.arange(len(bar)) - b['st'][bar] + 1)/ln[bar]; add = base[bar] + step[bar]*fr
    z = {k: d[k] + add for k in 'ohl'}; q = {k: v for k, v in b.items()}; q['O'] = z['o'][b['st']]; q['C'] = b['C'] + base + step; q['H'] = np.maximum(np.maximum.reduceat(z['h'], b['st']), q['C']); q['L'] = np.minimum(np.minimum.reduceat(z['l'], b['st']), q['C']); z['4h'] = q; return Mkt(M.inst, d=z)
if __name__ == '__main__':
    for i in ('nq', 'es'):
        M = Mkt(i)
        for size in (0., .05, .1, .15):
            v = [M_.trades(mmin=3) for M_ in (planted(M, np.random.default_rng(900 + s), size) for s in range(6))]; print(i, 'planted push of', size, 'ATR a bar: 3-touch break avg', [round(x.usd.mean()) for x in v], flush=True)
    G = pd.read_csv('results/grid.csv')
    with Pool(2) as p: R = pd.DataFrame(p.map(one, [(i, 5000 + s) for s in range(40) for i in ('nq', 'es')], chunksize=1), columns=['market', 'seed', 'above', 't2', 'best_t', 'median'])
    R.to_csv('results/grid_fake.csv', index=False)
    for i in ('nq', 'es'): z = R[R.market == i]; a = int((G[i+'_avg'] > 0).sum()); tt = G[i+'_t'][G[i+'_n'] >= 10]; print(i, 'versions above zero, real', a, 'fake charts', sorted(z.above)[::4], 'mean', z.above.mean(), 'share of fakes with at least as many', (z.above >= a).mean(), '| best t real', round(tt.max(), 2), 'fake mean', round(z.best_t.mean(), 2), 'share', (z.best_t >= tt.max()).mean(), '| t>2 real', int((tt > 2).sum()), 'fake', z.t2.mean())
