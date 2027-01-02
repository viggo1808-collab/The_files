"""Every entry in both directions, with every stop and exit, in R after costs.

build.py search   2010 to 2017
build.py exam     2018 to 3 May 2023
"""

import sys
from core import *
import time
import pickle
from multiprocessing import Pool

part = sys.argv[1]
syms = SYMS + (LATE if part == "exam" else [])


def one(y):
    P = prep(y)
    D = P["date"]
    inp = (D < SPLIT) if part == "search" else (D >= SPLIT)
    out = {}
    isred = np.array([d in RED for d in D])
    big = np.array([d in BIG3 for d in D])
    for w in range(3):
        for tf in (1, 5):
            for g in (0, 1):
                T, onr = find(P, w, tf, g)
                if (w, "sh") not in out:
                    s = pd.Series(onr)
                    so = (s / s.rolling(20, min_periods=10).mean().shift(1)).values
                    out[(w, "sh")] = (np.nan_to_num(P["sh_y"]) >= 2) | (np.nan_to_num(so) >= 2)
                T = T[inp[T[:, 0].astype(int)]]
                n = len(T)
                A = np.zeros((n, 2, 2, 5), np.float32)
                C = A.copy()
                A2 = A.copy()
                AD = np.full_like(A, np.nan)
                G = A.copy()
                pre = np.zeros((n, 2), np.float32)
                Y = np.zeros((n, 2, 2, 5), np.int8)
                for a, dv in enumerate((1, -1)):
                    dirs = np.full(n, dv)
                    for b, mu in enumerate((1, 2)):
                        for e, ex in enumerate(EXITS):
                            p, x, yy = walk(P, T, dirs, mu, ex)
                            r, cst, cin = netR(P, T, p, x, yy, mu)
                            A[:, a, b, e] = r
                            C[:, a, b, e] = cst
                            A2[:, a, b, e] = r - cst
                            G[:, a, b, e] = r + cst
                            Y[:, a, b, e] = yy
                            pre[:, b] = cin
                            p, x, yy = walk(P, T, dirs, mu, ex, delay=1)
                            r, cst, _ = netR(P, T, p, x, yy, mu)
                            r = np.where(yy == 0, np.nan, r)
                            AD[:, a, b, e] = r
                out[(w, tf, g)] = dict(T=T, net=A, net2=A2, late=AD, gross=G, why=Y, pre=pre)
    out.update(date=D, red=isred, big3=big, trend=P["trend"], inp=inp)
    pickle.dump(out, open(f"{ROOT}/results/{part}_{y}.pkl", "wb"))
    return y, inp.sum(), len(out[(1, 1, 0)]["T"])


if __name__ == "__main__":
    t = time.time()
    with Pool(2) as p:
        for r in p.imap_unordered(one, syms):
            print(*r, end="; ", flush=True)
    print("\n%.0fs" % (time.time() - t))
