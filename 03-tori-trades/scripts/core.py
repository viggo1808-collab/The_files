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
