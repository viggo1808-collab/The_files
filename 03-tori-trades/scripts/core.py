"""Runs the line engine and turns trades into dollars at $1,000 risk."""
import numpy as np, pandas as pd, ctypes as ct, pickle, os
lib = ct.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'liblines.so')); D = np.ctypeslib.ndpointer(np.float64, flags='C'); I = np.ctypeslib.ndpointer(np.int32, flags='C'); i_, d_ = ct.c_int, ct.c_double
lib.draw.argtypes = [i_, D, D, D, D, i_, d_, i_, i_, i_, i_, i_, i_, D, i_, D]; lib.trade.argtypes = [i_, I, I, D, D, D, D, D, D, D, i_, D, i_, d_, d_, i_, d_, d_, D, i_, d_]
SPEC = dict(nq=dict(pv=20., mpv=2.), es=dict(pv=50., mpv=5.)); FEE, MFEE, TICK, RISK = 5., 1.5, .25, 1000.
COLS = ['t', 'side', 'touches', 'A', 'B', 'b0', 'm0', 'entry', 'stop', 'risk', 'b1', 'm1', 'exit', 'why']
def atr(b, n=14):
    pc = np.r_[np.nan, b['C'][:-1]]; tr = np.fmax(b['H'], pc) - np.fmin(b['L'], pc); return pd.Series(tr).rolling(n).mean().values
