"""Count NQ as taught and the Dow version again: file 01 engine for the setups, a plain loop for the exits,
costs typed in by hand.
"""

import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE + "/../../01-ict-silver-bullet/scripts")
from core import prep
import engine as E1
import pandas as pd
import numpy as np

red = pd.read_csv(HERE + "/../ext/ff.csv", usecols=["DateTime", "Currency", "Impact"])
red = red[(red.Currency == "USD") & (red.Impact == "High Impact Expected")]
u = pd.to_datetime(red.DateTime, utc=True).dt.tz_convert("America/New_York")
RED = set(np.where(red.DateTime.str[11:16] == "00:00", red.DateTime.str[:10], u.dt.strftime("%Y-%m-%d")))


def days(P):
    out = []
    for i in range(P["n"]):
        if P["skip"][i] or np.isnan(P["pdh"][i]):
            continue
        a, b = P["st"][i], P["en"][i]
        out.append(
            dict(
                sess=P["date"][i],
                m=P["m"][a:b],
                o=P["o"][a:b] / UNIT,
                h=P["h"][a:b] / UNIT,
                l=P["l"][a:b] / UNIT,
                c=P["c"][a:b] / UNIT,
                pdh=P["pdh"][i] / UNIT,
                pdl=P["pdl"][i] / UNIT,
            )
        )
    return out


def go(y, tf, Rm, pv, tick, fee, slip, filt):
    global UNIT
    P = prep(y)
    UNIT = (tick / P["step"]) / 0.25  # file 01 has a fixed tick of 0.25, so one Dow point goes in as 0.25
    D = days(P)
    by = {d["sess"]: d for d in D}
    B = E1.run(D, W=600, tf=tf, R=Rm, through=1)
    rows = []
    chg = []
    op = []
    for i in range(P["n"]):
        a = P["st"][i]
        j = a + np.searchsorted(P["m"][a : P["en"][i]], 570)
        op.append(P["o"][j])
        chg.append(0 if i == 0 else (P["rc"][i] - op[i] if P["skip"][i] else P["rc"][i] - P["rc"][i - 1]))
    adj = pd.Series(np.cumsum(chg), P["date"])
    tr = np.sign(adj - adj.rolling(50).mean()).shift(1)
    for r in B.itertuples():
        d = by[r.sess]
        m = d["m"]
        i0 = np.searchsorted(m, r.t_in)
        dr = r.dir
        ent = r.entry
        rk = r.risk
        st = ent - dr * rk
        tg = ent + dr * Rm * rk
        res = None
        for q in range(i0, len(m)):
            if m[q] >= 960:
                res = dr * (d["o"][q] - ent)
                w = "time"
                break
            if d["l"][q] <= st if dr == 1 else d["h"][q] >= st:
                res = -rk if (q == i0 or dr * (d["o"][q] - st) >= 0) else dr * (d["o"][q] - ent)
                w = "stop"
                break
            if q > i0 and (d["h"][q] >= tg + 0.25 if dr == 1 else d["l"][q] <= tg - 0.25):
                res = Rm * rk
                w = "target"
                break
        if res is None:
            res = dr * (d["c"][-1] - ent)
            w = "time"
        usd = rk / 0.25 * tick * pv
        s = slip(r.sess.year)
        cost = fee + 2 * s + (s if w == "stop" else 0)
        rows.append(
            dict(
                sess=r.sess,
                dir=dr,
                trend=tr.get(r.sess, 0) * dr,
                pre=(fee + 2 * s) / usd,
                net=1000 * (res / 0.25 * tick * pv - cost) / usd,
            )
        )
    T = pd.DataFrame(rows)
    T = T[filt(T)]
    a, b = T[T.sess < "2018"], T[T.sess >= "2018"]
    print(
        y,
        "search",
        len(a),
        round(a.net.mean(), 1),
        "exam",
        len(b),
        round(b.net.mean(), 1),
        "sum",
        round(b.net.sum()),
        "all",
        len(T),
        round(T.net.sum()),
        "win",
        round((T.net > 0).mean(), 4),
    )


go("NQ", 1, 2.0, 20, 0.25, 4.48, lambda y: 6.26, lambda T: T.net == T.net)
S = pd.read_csv(HERE + "/../tables/slippage_by_year.csv")
S = S[S.symbol == "YM"].set_index("year").slippage_usd_per_side_day
go(
    "YM",
    5,
    3.0,
    5,
    1.0,
    4.48,
    lambda y: S[y] if y < 2021 else 5.76,
    lambda T: (T.pre <= 0.10) & (T.trend < 0) & T.sess.dt.strftime("%Y-%m-%d").isin(RED),
)
