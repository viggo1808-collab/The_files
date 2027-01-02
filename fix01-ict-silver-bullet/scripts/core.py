"""Silver Bullet engine for all markets.

Same rules as 01-ict-silver-bullet/scripts/engine.py, rewritten with numba so that
thousands of versions run in minutes. Prices are whole numbers of the market's smallest step.
data/ stops at 3 May 2023: export.py never stores a later row.
"""

import numpy as np
import pandas as pd
import numba as nb
import os
import functools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = "data"  # open_vault.py points this at data_open
LOCK = pd.Timestamp("2023-05-03")  # last day that may be used
SPLIT = pd.Timestamp("2018-01-01")  # search years before, exam years after
COST = pd.read_csv(ROOT + "/tables/costs_46_markets.csv").set_index("symbol")
SLIP = pd.read_csv(ROOT + "/tables/slippage_by_year.csv").set_index(["symbol", "year"])
SKIP = pd.read_csv(ROOT + "/tables/nights_to_skip_46_markets.csv")
SKIP = SKIP[SKIP.session <= "2023-05-03"].groupby("symbol").session.apply(lambda s: set(pd.to_datetime(s)))
# micros have the same price as the big contract, RTY and KE start too late for the search
MICRO = ["MES", "MNQ", "MYM", "M2K", "MCL", "MGC", "SIL"]
LATE = ["RTY", "KE"]
SYMS = [s for s in COST.index if s not in MICRO + LATE]
WINS = [(180, 540), (600, 960), (840, 960)]  # window start, flat time (New York minutes)
EXITS = ["1R", "2R", "3R", "2R_BE", "close"]
red = pd.read_csv(ROOT + "/data/red_raw.csv", parse_dates=["date"])
RED = set(red.date)
JOBS = ["Non-Farm Employment Change"]
CPI = ["CPI m/m", "CPI y/y", "Core CPI m/m"]
FED = ["FOMC Statement", "Federal Funds Rate"]
BIG3 = set(red[red.Event.isin(JOBS + CPI + FED)].date)


def load(y):
    """minute bars of one market: time, open, high, low, close, step size"""
    z = np.load(f"{ROOT}/{DATA}/{y}.npz")
    m = np.r_[z["m0"], z["m0"][0] + np.cumsum(z["dm"].astype(np.int64))]
    dc = z["o"].astype(np.int64) + z["c"]
    c = np.cumsum(dc)
    o = c - z["c"]
    h = np.maximum(o, c) + z["h"]
    l = np.minimum(o, c) - z["l"]
    return m, o, h, l, c, float(z["step"][0])
