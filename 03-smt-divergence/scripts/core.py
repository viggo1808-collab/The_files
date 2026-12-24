"""Loads the development sessions and builds the paired NQ/ES bars."""
import numpy as np, pandas as pd, pickle, os
D = os.environ.get('SMT_DAYS', 'data')

def load():
    nq = {d['sess']: d for d in pickle.load(open(f'{D}/days_dev.pkl', 'rb'))}; es = {d['sess']: d for d in pickle.load(open(f'{D}/es_days_dev.pkl', 'rb'))}
    both = sorted(set(nq) & set(es)); assert max(both) < pd.Timestamp('2023-12-16')
    keep = [s for s in both if nq[s]['sym'][2:] == es[s]['sym'][2:]]
    print(f'{len(nq)} NQ sessions, {len(es)} ES, {len(both)} shared, {len(both)-len(keep)} dropped (different expiry month), {len(keep)} used', keep[0].date(), keep[-1].date())
    return [nq[s] for s in keep], [es[s] for s in keep]

def bars(d, tf):
    m = d['m']; k = np.floor_divide(m, tf) * tf; st = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; en = np.r_[st[1:], len(m)] - 1
    return k[st], d['o'][st], np.maximum.reduceat(d['h'], st), np.minimum.reduceat(d['l'], st), d['c'][en]

class Market:
    """A = traded market, B = the second opinion."""
    def __init__(self, A, B):
        self.A, self.B, self.idx = A, B, pd.DatetimeIndex([d['sess'] for d in A]); self.cache = {}
        self.off1 = np.r_[0, np.cumsum([len(d['m']) for d in A])].astype(np.int64)
        self.m1 = np.concatenate([d['m'] for d in A]).astype(np.int32); self.p1 = {k: np.concatenate([d[k] for d in A]).astype(float) for k in 'ohlc'}
        def lv(d, side):
            on = d['m'] < 510; return (d['pdh'], d['h'][on].max() if on.any() else np.nan) if side < 0 else (-d['pdl'], -d['l'][on].min() if on.any() else np.nan)
        self.lev = {s: np.array([lv(a, s) + lv(b, s) for a, b in zip(A, B)], float).copy() for s in (-1, 1)}
    def tfb(self, tf):
        if tf in self.cache: return self.cache[tf]
        off, tm, e1, N, E = [0], [], [], [[] for _ in range(4)], [[] for _ in range(4)]
        for s, (a, b) in enumerate(zip(self.A, self.B)):
            ka, *pa = bars(a, tf); kb, *pb = bars(b, tf); k, ia, ib = np.intersect1d(ka, kb, return_indices=True)
            tm.append(k); off.append(off[-1] + len(k)); e1.append(self.off1[s] + np.searchsorted(a['m'], k + tf))
            for q in range(4): N[q].append(pa[q][ia]); E[q].append(pb[q][ib])
        r = (np.array(off, np.int64), np.concatenate(tm).astype(np.int32), np.concatenate(e1).astype(np.int64), [np.concatenate(x).astype(float) for x in N], [np.concatenate(x).astype(float) for x in E])
        self.cache[tf] = r; return r
