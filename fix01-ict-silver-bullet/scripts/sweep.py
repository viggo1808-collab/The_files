"""The hunt: 15,120 versions in 37 markets on the search years, then again with a coin picking every direction.

sweep.py 1000   number of coin hunts
"""

import sys
from core import *
import pickle
import time
import json

W3 = ["3-4", "10-11", "14-15"]
TF = [1, 5]
GAP = ["any", "big"]
ST = ["taught", "2x"]
SIDE = ["both", "long", "short"]
DAYS = ["all", "no_red", "no_big3", "red_only", "no_shock", "shock_only", "no_red_no_shock"]
TR = ["ignored", "with", "against"]
CO = ["all", "max10"]
SHAPE = (3, 2, 2, 2, 5, 3, 7, 3, 2)
NV = int(np.prod(SHAPE))
assert NV == 15120


def name(v):
    w, t, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
    return dict(
        window=W3[w],
        tf=TF[t],
        gap=GAP[g],
        stop=ST[b],
        exit=EXITS[e],
        side=SIDE[s],
        days=DAYS[d],
        trend=TR[r],
        cost=CO[c],
    )


def flat(part, syms, key="net"):
    """all trades in one table: result if long, result if short, and what is known before the entry"""
    OL = []
    OS = []
    M = []
    dates = pd.bdate_range("2010-06-07", LOCK)
    di = {d: i for i, d in enumerate(dates)}
    grp = sorted(COST.group.unique())
    for im, y in enumerate(syms):
        Z = pickle.load(open(f"{ROOT}/results/{part}_{y}.pkl", "rb"))
        dd = np.array([di.get(x, -1) for x in Z["date"]])
        for w in range(3):
            for it, tf in enumerate(TF):
                for g in range(2):
                    z = Z[(w, tf, g)]
                    T = z["T"]
                    n = len(T)
                    if not n:
                        continue
                    d = T[:, 0].astype(int)
                    rd = Z["red"][d]
                    b3 = Z["big3"][d]
                    sh = Z[(w, "sh")][d]
                    bits = 1 + 2 * (~rd) + 4 * (~b3) + 8 * rd + 16 * (~sh) + 32 * sh + 64 * ((~rd) & (~sh))
                    OL.append(z[key][:, 0].reshape(n, 10))
                    OS.append(z[key][:, 1].reshape(n, 10))
                    M.append(
                        np.c_[
                            np.full(n, im),
                            np.full(n, (w * 2 + it) * 2 + g),
                            dd[d],
                            T[:, 1],
                            Z["trend"][d],
                            bits,
                            z["pre"][:, 0] <= 0.10,
                            z["pre"][:, 1] <= 0.10,
                            np.full(n, grp.index(COST.group[y])),
                            np.full(n, w),
                        ].astype(np.int64)
                    )
    return np.concatenate(OL), np.concatenate(OS), np.concatenate(M), len(dates), len(grp)
