"""Every version in the locked list, on NQ and ES"""
import sys, time, itertools; sys.path.insert(0, 'scripts'); from core import *
G = [dict(mmin=a, k=k, tol=t, maxd=m, entry=e, trail=s, tgt=g) for k, t, a, e, m, s, g in itertools.product((2, 3, 5), (.1, .2), (2, 3, 4), ('close', 'break', 'confirm'), (2., 3., 5.), (0, 1, 2), (0., 2., 3.))]
def run(M, v): v = dict(v); e = v.pop('entry'); return M.trades(type=1 if e == 'break' else 0, confirm=1 if e == 'confirm' else 0, **v)
def sweep(M): out = []; [out.append((len(x), x.usd.mean() if len(x) else np.nan, x.usd.std() if len(x) > 1 else np.nan)) for x in (run(M, v) for v in G)]; return np.array(out)
