"""Three checks of the engine: against file 01, against a slow re-walk of the exits, and the fills."""

import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE + "/../../01-ict-silver-bullet/scripts")
from core import *
import engine as E1
import random


# 1. file 01 engine, other windows, candles and targets
def days(P):
    out = []
    for i in range(P["n"]):
        if P["skip"][i] or np.isnan(P["pdh"][i]):
            continue
        a, b = P["st"][i], P["en"][i]
        s = P["step"]
        out.append(
            dict(
                sess=P["date"][i],
                m=P["m"][a:b],
                o=P["o"][a:b] * s,
                h=P["h"][a:b] * s,
                l=P["l"][a:b] * s,
                c=P["c"][a:b] * s,
                pdh=P["pdh"][i] * s,
                pdl=P["pdl"][i] * s,
            )
        )
    return out


for y in ("NQ", "ES"):
    P = prep(y)
    D = days(P)
    for W, X, tf, Rm, ex in [
        (180, 540, 1, 1.0, "1R"),
        (180, 540, 5, 3.0, "3R"),
        (600, 960, 5, 2.0, "2R"),
        (840, 960, 1, 3.0, "3R"),
        (840, 960, 5, 1.0, "1R"),
    ]:
        w = {180: 0, 600: 1, 840: 2}[W]
        T, _ = find(P, w, tf, 0, through=0)
        p, x, yy = walk(P, T, T[:, 1], 1, ex, through=0)
        A = pd.DataFrame(dict(sess=P["date"][T[:, 0].astype(int)], dir=T[:, 1], pts=p * P["step"]))
        B = E1.run(D, W=W, tf=tf, R=Rm)
        M = A.merge(B, on="sess", how="outer")
        ok = ((M.dir_x == M.dir_y) & ((M.pts_x - M.pts_y).abs() < 1e-6)).sum()
        print(y, W, tf, ex, "new", len(A), "old", len(B), "identical", ok)
# 2. walk random trades again in plain Python: both directions, both stops, every exit
random.seed(4)
bad = 0
tot = 0
for y in ["GC", "6E", "ZC", "CL", "LE", "ZN", "PA", "YM"]:
    P = prep(y)
    for w, tf, g in [(1, 1, 0), (0, 5, 1), (2, 1, 1), (1, 5, 0)]:
        T, _ = find(P, w, tf, g)
        if len(T) < 5:
            continue
        for mu in (1, 2):
            for ex in EXITS:
                for sgn in (1, -1):
                    p, x, yy = walk(P, T, T[:, 1] * sgn, mu, ex)
                    for i in random.sample(range(len(T)), 5):
                        d = int(T[i, 0])
                        D = int(T[i, 1] * sgn)
                        f = int(T[i, 2])
                        ent = T[i, 3]
                        rk = T[i, 4] * mu
                        b = P["en"][d]
                        tk = P["tick"]
                        Rm = {"1R": 1, "2R": 2, "3R": 3, "2R_BE": 2, "close": None}[ex]
                        s = ent - D * rk
                        res = None
                        X = WINS[w][1]
                        for k in range(f, b):
                            if P["m"][k] >= X:
                                res = D * (P["o"][k] - ent)
                                break
                            lo, hi, op = P["l"][k], P["h"][k], P["o"][k]
                            adv = lo if D == 1 else hi
                            fav = hi if D == 1 else lo
                            if not (k == f and sgn == -1) and D * (adv - s) <= 0:
                                res = D * (s - ent) if (k == f or D * (op - s) >= 0) else D * (op - ent)
                                break
                            if Rm and k > f and D * (fav - (ent + D * Rm * rk)) >= tk:
                                res = Rm * rk
                                break
                            if ex == "2R_BE" and k > f and D * (fav - ent) >= rk:
                                s = ent
                        if res is None:
                            res = D * (P["c"][b - 1] - ent)
                        tot += 1
                        bad += abs(res - p[i]) > 1e-6
print("slow re-walk: checked", tot, "different", bad)

# 3. price really traded one tick through the limit, inside the window
for y in ["GC", "NQ"]:
    P = prep(y)
    T, _ = find(P, 1, 1, 1)
    f = T[:, 2].astype(int)
    dr = T[:, 1]
    print(
        y,
        "fill ok",
        np.all(np.where(dr > 0, P["l"][f] <= T[:, 3] - P["tick"], P["h"][f] >= T[:, 3] + P["tick"])),
        "time",
        P["m"][f].min(),
        P["m"][f].max(),
        "gap>=avg",
        np.all(T[:, 10] >= T[:, 11]),
    )
