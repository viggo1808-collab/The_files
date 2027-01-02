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
