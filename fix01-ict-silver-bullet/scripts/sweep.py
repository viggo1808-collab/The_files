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
