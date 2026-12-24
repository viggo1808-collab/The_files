"""Loads the development sessions, builds the paired NQ/ES bars, runs the C engine for both sides, adds costs."""
import numpy as np, pandas as pd, pickle, ctypes as C, os
D = os.environ.get('SMT_DAYS', 'data'); HERE = os.path.dirname(os.path.abspath(__file__))
TICK = 0.25; COST = {'NQ': dict(pv=20., fee=5.), 'MNQ': dict(pv=2., fee=1.5), 'ES': dict(pv=50., fee=5.), 'MES': dict(pv=5., fee=1.5)}
COLS = ['s','t','sig','state','key','bL','oi','oj','b','entry','stop','target','t_in','t_out','exit','why','risk','pts','surv','r0','r1','atr','f15','f30','f60','f120']
STATE = {0:'NONE',1:'SMT_N',2:'SMT_E',3:'AGREE',4:'OFFLEG'}
NAMES = {1:'SMT alone',2:'FVG',3:'Inversion FVG',4:'Order block',5:'Breaker'}
class P(C.Structure): _fields_ = [(k, C.c_int) for k in 'tf n tol look alive W0 W1 X expiry mid setup through delay stopbuf'.split()] + [('R', C.c_double)]
lib = C.CDLL(os.path.join(HERE, 'libsmt.so')); pt = lambda a: a.ctypes.data_as(C.c_void_p)
BASE = dict(tf=5, n=3, tol=2, look=48, alive=12, W0=510, W1=660, X=960, expiry=60, mid=0, setup=2, through=0, delay=0, stopbuf=1, R=2.0)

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
    def run(self, **kw):
        q = dict(BASE); q.update(kw); par = P(**q); off, tm, e1, N, E = self.tfb(q['tf']); out = []
        for side in (-1, 1):
            f = lambda o, h, l, c: (o, h, l, c) if side < 0 else (-o, -l, -h, -c)
            o1, h1, l1, c1 = [np.ascontiguousarray(x) for x in f(*[self.p1[k] for k in 'ohlc'])]; No, Nh, Nl, Nc = [np.ascontiguousarray(x) for x in f(*N)]; Eh = np.ascontiguousarray(f(*E)[1])
            mx = 600000; buf = np.empty((mx, 26)); n = lib.scan(len(self.A), pt(self.off1), pt(self.m1), pt(o1), pt(h1), pt(l1), pt(c1), pt(off), pt(tm), pt(No), pt(Nh), pt(Nl), pt(Nc), pt(Eh), pt(e1), pt(self.lev[side]), C.byref(par), pt(buf), mx)
            assert n >= 0; d = pd.DataFrame(buf[:n].copy(), columns=COLS); d['dir'] = side
            if side > 0:
                for c in ('entry', 'stop', 'target', 'exit'): d[c] = -d[c]
            out.append(d)
        d = pd.concat(out, ignore_index=True)
        for c in ('s','t','sig','state','key','bL','oi','oj','b','why','surv','r0','r1','t_in','t_out'): d[c] = d[c].astype(int)
        d['sess'] = self.idx[d['s']]; d['setup'] = q['setup']; d['smt'] = d['state'].isin([1, 2]); d['mkt'] = q['setup'] == 1
        return d.sort_values(['s', 'sig', 'dir'], kind='stable').reset_index(drop=True)

def cost(d, inst='NQ', fee_mult=1, slip=1, slip_limit=0):
    """net dollars and net R. slip ticks on stops, time exits and market entries; slip_limit on limit fills."""
    c = COST[inst]; mk = d['mkt'].astype(int) if 'mkt' in d else 0
    ticks = np.where(d['why'] == 1, slip_limit, slip) + mk * slip + (1 - mk) * slip_limit
    usd = (d['pts'] - ticks * TICK) * c['pv'] - c['fee'] * fee_mult
    return usd, usd / (d['risk'] * c['pv'])

def filled(d, inst='NQ', **kw):
    x = d[d['why'] >= 0].copy(); x['usd'], x['Rn'] = cost(x, inst, **kw); x['gross'] = x['pts'] * COST[inst]['pv']; return x

def one_at_a_time(x):
    x = x.sort_values(['s', 't_in'], kind='stable')   # by FILL time. Sorting by signal time looks into the future (see results/bug.txt)
    keep = []; s0, busy = -1, -9999
    for i, (s, a, b) in enumerate(zip(x['s'].values, x['t_in'].values, x['t_out'].values)):
        if s != s0: s0, busy = s, -9999
        if a > busy: keep.append(i); busy = b
    return x.iloc[keep]
