"""Runs the line engine and turns trades into dollars at $1,000 risk."""
import numpy as np, pandas as pd, ctypes as ct, pickle, os
lib = ct.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'liblines.so')); D = np.ctypeslib.ndpointer(np.float64, flags='C'); I = np.ctypeslib.ndpointer(np.int32, flags='C'); i_, d_ = ct.c_int, ct.c_double
lib.draw.argtypes = [i_, D, D, D, D, i_, d_, i_, i_, i_, i_, i_, i_, D, i_, D]; lib.trade.argtypes = [i_, I, I, D, D, D, D, D, D, D, i_, D, i_, d_, d_, i_, d_, d_, D, i_, d_]
SPEC = dict(nq=dict(pv=20., mpv=2.), es=dict(pv=50., mpv=5.)); FEE, MFEE, TICK, RISK = 5., 1.5, .25, 1000.
COLS = ['t', 'side', 'touches', 'A', 'B', 'b0', 'm0', 'entry', 'stop', 'risk', 'b1', 'm1', 'exit', 'why']
def atr(b, n=14):
    pc = np.r_[np.nan, b['C'][:-1]]; tr = np.fmax(b['H'], pc) - np.fmin(b['L'], pc); return pd.Series(tr).rolling(n).mean().values
class Mkt:
    def __init__(s, inst, tf='4h', d=None):
        s.inst = inst; s.d = d or pickle.load(open(f'data/{inst}.pkl', 'rb')); s.b = s.d[tf]; s.a = atr(s.b); s.n = len(s.a); s.mem = {}; s.raw = False
        s.o, s.h, s.l = (np.ascontiguousarray(s.d[k], np.float64) for k in 'ohl'); s.O, s.H, s.L, s.C = (np.ascontiguousarray(s.b[k], np.float64) for k in 'OHLC')
    def draw(s, k=3, tol=.2, gap=6, week=30, look=390, mmin=3, mmax=99, type=0):
        key = (k, tol, gap, week, look, mmin, mmax, type)
        if key not in s.mem:
            ev = np.zeros((60000, 8)); sf = np.zeros((s.n, 2, 4)); ne = lib.draw(s.n, s.H, s.L, s.C, s.a, k, tol, gap, week, look, mmin, mmax, type, ev, len(ev), sf); assert ne < len(ev); ev = ev[:ne]
            s.mem[key] = ev[np.lexsort((-ev[:, 3], ev[:, 0]))].copy(), sf
        return s.mem[key]
    def trades(s, confirm=0, maxd=3., buf=.25, trail=0, tgt=0., all=0, ev=None, hard=0., **kw):
        e, sf = s.draw(**kw); e = np.ascontiguousarray(e if ev is None else ev); out = np.zeros((len(e) + 1, 14))
        n = lib.trade(s.n, s.b['st'], s.b['en'], s.o, s.h, s.l, s.O, s.C, s.a, e, len(e), sf, confirm, maxd, buf, trail, tgt, TICK, out, all, hard)
        return s.money(pd.DataFrame(out[:n], columns=COLS))
    def money(s, x, fee=1., slip=1.):
        q = SPEC[s.inst]; x = x.copy(); 
        for c in ('t', 'side', 'touches', 'A', 'B', 'b0', 'm0', 'b1', 'm1', 'why'): x[c] = x[c].astype(int)
        cr = np.r_[0, np.cumsum(s.b['roll'])]; x['rolls'] = cr[x.b1 + 1] - cr[x.b0 + 1]; x['pts'] = x.side*(x.exit - x.entry); x['mic'] = np.floor(RISK/(x.risk*q['mpv']) + 1e-9); big = x.mic//10; sm = x.mic % 10
        fees = big*FEE + sm*MFEE; ex = np.select([x.why == 1, x.why == 3], [2., 0.], 1.)*TICK*slip; x['usd'] = (x.pts - ex - (slip - 1)*TICK)*q['mpv']*x.mic - fees*fee - x.rolls*(fees*fee + 2*TICK*slip*q['mpv']*x.mic); x['gross'] = (x.pts + TICK)*q['mpv']*x.mic
        x['R'] = x.usd/RISK; x['year'] = pd.DatetimeIndex(s.b['t'][x.b0]).year; x['sess'] = s.b['sess'][x.b1]; x['bars'] = x.b1 - x.b0 + 1; return (x if s.raw else x[x.mic > 0]).reset_index(drop=True)
def boot(r, n=10000, seed=1):
    r = np.asarray(r); g = np.random.default_rng(seed); return np.percentile([g.choice(r, len(r)).mean() for _ in range(n)], [2.5, 97.5]) if len(r) > 1 else [np.nan]*2
def stat(x):
    if not len(x): return dict(n=0)
    w = x.usd[x.usd > 0]; l = x.usd[x.usd <= 0]; lo, hi = boot(x.usd, 4000); eq = x.usd.cumsum(); return dict(n=len(x), per_year=len(x)/13.5, avg=x.usd.mean(), lo=lo, hi=hi, win=(x.usd > 0).mean(), avg_win=w.mean(), avg_loss=l.mean(), total=x.usd.sum(), gross=x.gross.mean(), dd=(eq.cummax().clip(lower=0) - eq).max(), days=np.median(x.bars)/6, long=(x.side > 0).mean(), size=x.mic.median())
SETUPS = {'3-touch break': dict(mmin=3), '2-touch break': dict(mmin=2, mmax=2), 'Bounce': dict(mmin=2, type=2)}
FIRST_BOUNCE = dict(mmin=2, type=2, trail=1)   # stop follows only the line it started on, see RULES_FIX.md
