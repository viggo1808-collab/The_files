"""Added after the locked plan, labelled as such: every version on reshuffled charts, and a chart with a real trend planted in it."""
import sys; sys.path.insert(0, 'scripts'); from core import *; from main import shuffled; from grid import sweep
from multiprocessing import Pool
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
