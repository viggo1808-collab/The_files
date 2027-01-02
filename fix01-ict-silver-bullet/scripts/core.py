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


@functools.lru_cache(maxsize=4)
def prep(y):
    """split the minutes into sessions and add everything that is known before the window"""
    m, o, h, l, c, step = load(y)
    ny = m - 1 + 60  # the file has the end of the minute in Chicago, this is the start in New York
    sd = (ny + 360) // 1440  # a session starts at 18:00 New York
    mi = (ny - sd * 1440).astype(np.int32)
    st = np.r_[0, np.nonzero(np.diff(sd))[0] + 1]
    en = np.r_[st[1:], len(m)]
    date = pd.to_datetime(sd[st], unit="D")
    assert date.max() <= LOCK
    n = len(st)
    rh = np.full(n, np.nan)
    rl = rh.copy()
    ro = rh.copy()
    rc = rh.copy()
    for i in range(n):
        a = st[i] + np.searchsorted(mi[st[i] : en[i]], 570)
        b = st[i] + np.searchsorted(mi[st[i] : en[i]], 960)
        if b > a:
            rh[i] = h[a:b].max()
            rl[i] = l[a:b].min()
            ro[i] = o[a]
            rc[i] = c[b - 1]
    ok = (date.dayofweek < 5) & ~np.isnan(rh)
    k = np.nonzero(ok)[0]
    st, en, date, rh, rl, ro, rc = st[k], en[k], date[k], rh[k], rl[k], ro[k], rc[k]
    n = len(k)
    sk = np.array([d in SKIP.get(y, set()) for d in date])
    pdh = np.r_[np.nan, rh[:-1]]
    pdl = np.r_[np.nan, rl[:-1]]
    chg = np.where(sk, rc - ro, rc - np.r_[np.nan, rc[:-1]])
    chg[0] = 0
    adj = pd.Series(np.cumsum(chg))
    tr = np.sign(adj - adj.rolling(50).mean()).shift(1).fillna(0).values
    rng = pd.Series(rh - rl)
    # yesterday's range against the 20 days before it
    sh_y = (rng / rng.rolling(20).mean().shift(1)).shift(1).values
    # fmt: off
    return dict(
        y=y, m=mi, o=o, h=h, l=l, c=c, st=st, en=en, date=date, skip=sk, n=n,
        pdh=pdh, pdl=pdl, rc=rc, trend=tr, sh_y=sh_y, step=step,
        tick=int(round(COST.tick_size[y] / step)),
        pv=COST.tick_value_usd[y] / COST.tick_size[y],
    )
    # fmt: on


@nb.njit(cache=True)
def _find(
    m, o, h, l, c, st, en, skip, pdh, pdl, W, X, tf, gapmode, tick, through, min_win, min_pre, out, onr
):
    """Sweep, first gap after it, fill on the retest. Writes one row per trade, columns in COLS."""
    T0 = W - 30
    WE = W + 60
    nt = 0
    for d in range(len(st)):
        a, b = st[d], en[d]
        if skip[d] or np.isnan(pdh[d]):
            continue
        i0 = a + np.searchsorted(m[a:b], T0)
        iW = a + np.searchsorted(m[a:b], W)
        iE = a + np.searchsorted(m[a:b], WE)
        if i0 >= b or m[b - 1] < WE:
            continue
        if iE - iW < min_win or iW - i0 < min_pre:
            continue
        P0 = o[i0]
        lv = np.empty(6)
        kd = np.empty(6, np.int64)
        sd = np.zeros(6, np.int64)
        nl = 0
        if i0 > a:
            sh = h[a:i0].max()
            sl = l[a:i0].min()
            onr[d] = sh - sl
            for v in (sh, sl):
                if v != P0:
                    lv[nl] = v
                    kd[nl] = 0
                    sd[nl] = 1 if v > P0 else -1
                    nl += 1
        for v in (pdh[d], pdl[d]):
            if v != P0:
                lv[nl] = v
                kd[nl] = 1
                sd[nl] = 1 if v > P0 else -1
                nl += 1
        orh = h[i0:iW].max()
        orl = l[i0:iW].min()
        side = np.zeros(iE - i0, np.int64)
        kind = np.zeros(iE - i0, np.int64)
        lev = np.zeros(iE - i0)
        for j in range(i0, iE):
            if j == iW:
                lv[nl] = orh
                kd[nl] = 2
                sd[nl] = 1
                nl += 1
                lv[nl] = orl
                kd[nl] = 2
                sd[nl] = -1
                nl += 1
            hb = False
            ls = False
            bh = -1e18
            bl = 1e18
            kh = 0
            kl = 0
            for q in range(nl):
                if sd[q] == 1 and h[j] > lv[q]:
                    hb = True
                    sd[q] = 0
                    if lv[q] > bh:
                        bh = lv[q]
                        kh = kd[q]
                elif sd[q] == -1 and l[j] < lv[q]:
                    ls = True
                    sd[q] = 0
                    if lv[q] < bl:
                        bl = lv[q]
                        kl = kd[q]
            if hb and ls:
                side[j - i0] = 9
            elif hb:
                side[j - i0] = 1
                kind[j - i0] = kh
                lev[j - i0] = bh
            elif ls:
                side[j - i0] = -1
                kind[j - i0] = kl
                lev[j - i0] = bl
        av = (h[i0:iW] - l[i0:iW]).mean()
        # candles of tf minutes inside the window
        nk = 0
        ks = np.empty(iE - iW, np.int64)
        ke = np.empty(iE - iW, np.int64)
        for j in range(iW, iE):
            if nk == 0 or m[j] // tf != m[ks[nk - 1]] // tf:
                ks[nk] = j
                nk += 1
            ke[nk - 1] = j
        KH = np.empty(nk, np.int64)
        KL = np.empty(nk, np.int64)
        KO = np.empty(nk, np.int64)
        KC = np.empty(nk, np.int64)
        for q in range(nk):
            KH[q] = h[ks[q] : ke[q] + 1].max()
            KL[q] = l[ks[q] : ke[q] + 1].min()
            KO[q] = o[ks[q]]
            KC[q] = c[ke[q]]
        taken = False
        for i in range(2, nk):
            if taken:
                break
            for dr in (-1, 1):
                if dr == -1:
                    if not (KL[i - 2] > KH[i] and KC[i - 1] < KO[i - 1]):
                        continue
                    lo = KH[i]
                    hi = KL[i - 2]
                else:
                    if not (KH[i - 2] < KL[i] and KC[i - 1] > KO[i - 1]):
                        continue
                    lo = KH[i - 2]
                    hi = KL[i]
                if hi - lo < tick:
                    continue
                if gapmode == 1 and hi - lo < av:
                    continue
                c1 = ks[i - 2]
                c3 = ke[i]
                sw = -1
                for j in range(c1, i0 - 1, -1):
                    if side[j - i0] != 0:
                        sw = j
                        break
                if sw < 0 or side[sw - i0] == 9 or side[sw - i0] != -dr:
                    continue
                other = 0
                for j in range(i0, sw):
                    if side[j - i0] == dr or side[j - i0] == 9:
                        other = 1
                if dr == -1:
                    ent = lo
                    stop = h[sw : c3 + 1].max() + tick
                else:
                    ent = hi
                    stop = l[sw : c3 + 1].min() - tick
                rk = abs(stop - ent)
                if rk <= 0:
                    continue
                fill = -1
                for k in range(c3 + 1, iE):
                    if (dr == -1 and h[k] >= ent + through * tick) or (
                        dr == 1 and l[k] <= ent - through * tick
                    ):
                        fill = k
                        break
                taken = True
                if fill < 0:
                    break
                xl = a + np.searchsorted(m[a:b], X)
                r = out[nt]
                r[0] = d
                r[1] = dr
                r[2] = fill
                r[3] = ent
                r[4] = rk
                r[5] = sw
                r[6] = kind[sw - i0]
                r[7] = lev[sw - i0]
                r[8] = c1
                r[9] = c3
                r[10] = hi - lo
                r[11] = av
                r[12] = other
                r[13] = xl
                r[14] = b
                nt += 1
                break
    return nt


@nb.njit(cache=True)
def _walk(m, o, h, l, c, T, dirs, mult, R, be, tick, through, delay, pts, xbar, why):
    """Follow every trade minute by minute.

    why: 1 stop, 2 target, 3 time, 0 no trade. If stop and target are in the same minute the
    stop counts, and the minute of the fill can't hit the target.
    """
    for i in range(len(T)):
        f = int(T[i, 2]) + delay
        ent = int(T[i, 3])
        rk = int(T[i, 4]) * mult
        xl = int(T[i, 13])
        b = int(T[i, 14])
        D = dirs[i]
        real = D == int(T[i, 1])
        stop = ent - D * rk
        tgt = ent + D * R * rk if R > 0 else 0
        p = ent
        if delay > 0:
            if f >= xl or f >= b:
                why[i] = 0
                continue
            p = o[f]
            if (D == 1 and p <= stop) or (D == -1 and p >= stop):
                why[i] = 0
                continue
            if R > 0 and ((D == 1 and p >= tgt) or (D == -1 and p <= tgt)):
                why[i] = 0
                continue
        s = stop
        done = False
        for k in range(f, b):
            if k >= xl:
                pts[i] = D * (o[k] - p)
                why[i] = 3
                xbar[i] = k
                done = True
                break
            first = k == f and delay == 0
            if not (first and not real):
                if (D == 1 and l[k] <= s) or (D == -1 and h[k] >= s):
                    e = s
                    if not first and ((D == 1 and o[k] < s) or (D == -1 and o[k] > s)):
                        e = o[k]  # opened beyond the stop
                    pts[i] = D * (e - p)
                    why[i] = 1
                    xbar[i] = k
                    done = True
                    break
            if R > 0 and not first:
                if (D == 1 and h[k] >= tgt + through * tick) or (D == -1 and l[k] <= tgt - through * tick):
                    pts[i] = D * (tgt - p)
                    why[i] = 2
                    xbar[i] = k
                    done = True
                    break
            if be and not first and ((D == 1 and h[k] >= ent + rk) or (D == -1 and l[k] <= ent - rk)):
                s = p if D * (p - s) > 0 else s
        if not done:
            pts[i] = D * (c[b - 1] - p)
            why[i] = 3
            xbar[i] = b - 1


# fmt: off
COLS = [
    "day", "dir", "fill", "entry", "risk",
    "sw", "kind", "level",          # bar of the sweep, which level, its price
    "c1", "c3", "gap", "av",        # first and last bar of the gap, its size, average candle before the window
    "other",                        # was the other side swept too
    "xl", "end",                    # time exit, end of the session
]
# fmt: on


def find(P, w, tf, gapmode, through=1, W=None, X=None):
    """all entries of one market for one window, candle size and gap filter"""
    if W is None:
        W, X = WINS[w]
    out = np.zeros((P["n"], 15))
    onr = np.full(P["n"], np.nan)
    # fmt: off
    n = _find(
        P["m"], P["o"], P["h"], P["l"], P["c"], P["st"], P["en"], P["skip"], P["pdh"], P["pdl"],
        W, X, tf, gapmode, P["tick"], through, 30, 10, out, onr,
    )
    # fmt: on
    return out[:n].copy(), onr


def walk(P, T, dirs, mult, ex, through=1, delay=0):
    """points, exit bar and exit reason for every entry. mult = stop distance, delay = minutes late"""
    R = {"1R": 1, "2R": 2, "3R": 3, "2R_BE": 2, "close": 0}[ex]
    n = len(T)
    pts = np.zeros(n)
    xb = np.zeros(n, np.int64)
    why = np.zeros(n, np.int64)
    # fmt: off
    _walk(
        P["m"], P["o"], P["h"], P["l"], P["c"], T, dirs.astype(np.int64),
        mult, R, ex == "2R_BE", P["tick"], through, delay, pts, xb, why,
    )
    # fmt: on
    return pts, xb, why


def sides(P, yrs, mins):
    """Slippage of one side in dollars. Day = 9:30 to 16:00 New York, 14:20 for grains and livestock."""
    y = P["y"]
    C = COST.loc[y]
    end = 860 if C.group in ("Grains", "Livestock") else 960
    day = (mins >= 570) & (mins < end)
    sd, sn = C.slippage_per_side_day, C.slippage_per_side_night
    if np.isnan(sn):
        sn = sd
    o = np.where(day, sd, sn).astype(float)
    if y in SLIP.index.get_level_values(0):
        for yr in np.unique(yrs):
            if yr < 2021:
                q = SLIP.loc[y]
                a = q.loc[yr] if yr in q.index else q.iloc[0]
                n_ = a.slippage_usd_per_side_night
                n_ = a.slippage_usd_per_side_day if np.isnan(n_) else n_
                k = yrs == yr
                o[k] = np.where(day[k], a.slippage_usd_per_side_day, n_)
    return o


def netR(P, T, pts, xb, why, mult, k=1.0):
    """result after costs, the cost, and the cost known before entry, all in R"""
    yrs = P["date"].year.values[T[:, 0].astype(int)]
    f = T[:, 2].astype(int)
    usd = T[:, 4] * mult * P["step"] * P["pv"]
    si = sides(P, yrs, P["m"][f])
    so = sides(P, yrs, P["m"][xb])
    cost = COST.fees_round_turn[P["y"]] + si + so * (1 + (why == 1))
    return (
        pts * P["step"] * P["pv"] / usd - k * cost / usd,
        cost / usd,
        (COST.fees_round_turn[P["y"]] + 2 * si) / usd,
    )
