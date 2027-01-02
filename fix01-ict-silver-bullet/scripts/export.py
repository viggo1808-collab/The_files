"""Turn the minute files into small npz files. Every row after the locked line is dropped while reading.

FUTURES_1MIN = folder with <SYMBOL>_1min.csv (Date,Time,Open,High,Low,Close, end of the minute, Chicago time)
"""

import pandas as pd
import numpy as np
import sys
import os
import time

D = os.environ["FUTURES_1MIN"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = pd.read_csv(ROOT + "/tables/slippage_by_year.csv")
step = s.groupby("symbol").smallest_step_in_file.min()
step["6M"] = 0.000005
END = pd.Timestamp("2023-05-03 17:00")
START = pd.Timestamp("2010-06-06 17:00")
for y in sys.argv[1:]:
    t0 = time.time()
    out = []
    st = step[y] if y in step.index else 0.25
    worst = 0
    for c in pd.read_csv(
        f"{D}/{y}_1min.csv",
        usecols=["Date", "Time", "Open", "High", "Low", "Close"],
        encoding="utf-8-sig",
        chunksize=800000,
        engine="c",
    ):
        c = c[(c.Date >= "2010-06-06") & (c.Date <= "2023-05-03")]
        if not len(c):
            continue
        ts = pd.to_datetime(c.Date + " " + c.Time, format="%Y-%m-%d %H:%M:%S")
        k = (ts <= END) & (ts > START)
        c = c[k.values]
        ts = ts[k]
        mn = (ts.values.astype("datetime64[m]").astype(np.int64)).astype(np.int32)
        p = c[["Open", "High", "Low", "Close"]].values / st
        q = np.round(p)
        worst = max(worst, np.abs(p - q).max() if len(p) else 0)
        out.append((mn, q.astype(np.int32)))
    m = np.concatenate([a for a, _ in out])
    q = np.concatenate([b for _, b in out])
    o, h, l, c = q.T
    pc = np.r_[0, c[:-1]]
    d = dict(
        m0=m[:1],
        dm=np.diff(m).astype(np.int32),
        o=(o - pc).astype(np.int32),
        h=(h - np.maximum(o, c)).astype(np.int32),
        l=(np.minimum(o, c) - l).astype(np.int32),
        c=(c - o).astype(np.int32),
        step=np.array([st]),
    )
    for k in ("dm", "o", "h", "l", "c"):
        if np.abs(d[k][1:]).max() < 32000 and k != "o":
            d[k] = d[k].astype(np.int16)
    np.savez_compressed(f"{ROOT}/data/{y}.npz", **d)
    print(
        y,
        len(m),
        "step",
        st,
        "worst %.4f" % worst,
        str(np.datetime64(int(m[0]), "m")),
        str(np.datetime64(int(m[-1]), "m")),
        "%.1fMB" % (os.path.getsize(f"{ROOT}/data/{y}.npz") / 1e6),
        "%.0fs" % (time.time() - t0),
        flush=True,
    )
