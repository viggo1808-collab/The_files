"""The locked years, opened once on 2 January 2027, for one version: the Dow (YM), number 7835.

open_vault.py known   the exam years again, has to give the known 112 trades and +$26,414
open_vault.py open    4 May 2023 to 1 May 2026, needs data_open/YM.npz

Rules and marks are in OPENING.md.
"""

import sys
import core
from core import *
from scipy import stats as st
import json

mode = sys.argv[1]
V = 7835
SHAPE = (3, 2, 2, 2, 5, 3, 7, 3, 2)
if mode == "open":
    core.LOCK = pd.Timestamp("2026-05-01")
    z = pd.read_csv(ROOT + "/tables/nights_to_skip_46_markets.csv")
    core.SKIP = {"YM": set(pd.to_datetime(z[(z.symbol == "YM") & (z.session <= "2026-05-01")].session))}
    core.DATA = "data_open"
    q = pd.read_csv(ROOT + "/tables/red_open.csv", parse_dates=["date"])
    RED = RED | set(q.date)
    BIG3 = BIG3 | set(q[q.big3 == 1].date)
    A, B = pd.Timestamp("2023-05-04"), pd.Timestamp("2026-05-01")
else:
    A, B = pd.Timestamp("2018-01-01"), pd.Timestamp("2023-05-03")
P = prep("YM")
D = P["date"]
CACHE = {}


def version(v):
    """every trade of version v in dollars: net, at double costs, one minute late, and the other way around"""
    w, t, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
    tf = (1, 5)[t]
    mu = (1, 2)[b]
    ex = EXITS[e]
    if (w, tf, g) not in CACHE:
        T, onr = find(P, w, tf, g)
        if ("sh", w) not in CACHE:
            o = pd.Series(onr)
            so = (o / o.rolling(20, min_periods=10).mean().shift(1)).values
            CACHE[("sh", w)] = (np.nan_to_num(P["sh_y"]) >= 2) | (np.nan_to_num(so) >= 2)
        CACHE[(w, tf, g)] = T[(D[T[:, 0].astype(int)] >= A) & (D[T[:, 0].astype(int)] <= B)]
    T = CACHE[(w, tf, g)]
    C = T[:, 1]
    di = T[:, 0].astype(int)
    dt = D[di]
    red_ = np.array([x in RED for x in dt])
    big = np.array([x in BIG3 for x in dt])
    sh = CACHE[("sh", w)][di]
    p, x, y = walk(P, T, C, mu, ex)
    net, cst, pre = netR(P, T, p, x, y, mu)
    p, x, yy = walk(P, T, C, mu, ex, delay=1)
    late, _, _ = netR(P, T, p, x, yy, mu)
    late = np.where(yy == 0, np.nan, late)
    p, x, yo = walk(P, T, -C, mu, ex)
    opp, _, _ = netR(P, T, p, x, yo, mu)
    q = [np.ones(len(T), bool), ~red_, ~big, red_, ~sh, sh, ~red_ & ~sh][d].copy()
    if s:
        q &= C == (1 if s == 1 else -1)
    if r:
        q &= C * P["trend"][di] == (1 if r == 1 else -1)
    if c:
        q &= pre.astype(np.float32) <= np.float32(0.10)
    return pd.DataFrame(
        dict(
            date=dt,
            dir=C,
            net=1000 * net,
            dbl=1000 * (net - cst),
            late=1000 * late,
            opp=1000 * opp,
            why=y,
            cost=pre,
            red=red_,
            tr=C * P["trend"][di],
        )
    )[q].reset_index(drop=True)


def neigh(v):
    """all versions with one knob moved one step"""
    i = list(np.unravel_index(v, SHAPE))
    o = []
    for a in range(9):
        for s in (-1, 1):
            j = i.copy()
            j[a] += s
            if 0 <= j[a] < SHAPE[a]:
                o.append(int(np.ravel_multi_index(j, SHAPE)))
    return o


T = version(V)
x = T.net.values
n = len(x)
p = 1 - st.t.cdf(x.mean() / x.std(ddof=1) * n**0.5, n - 1)
xs = np.sort(x)[: n - int(np.ceil(0.05 * n))]
N = [version(j) for j in neigh(V)]
nb_ = np.mean([a.net.sum() > 0 for a in N if len(a)])
marks = [
    bool(n >= 30 and x.mean() > 0),
    bool(p <= 0.05),
    bool(T.dbl.mean() > 0),
    bool(T.late.mean() > 0),
    bool(xs.mean() > 0),
    bool(nb_ >= 0.5),
]
verdict = (
    "FIXED"
    if all(marks)
    else ("STILL A MAYBE" if marks[0] and marks[2] and marks[3] and marks[4] else "DEAD")
)
g = np.random.default_rng(20270102)
coin = np.where(g.random((20000, n)) < 0.5, x, T.opp.values).sum(1)
base = version(int(np.ravel_multi_index([1, 0, 0, 0, 1, 0, 0, 0, 0], SHAPE)))
out = dict(
    mode=mode,
    first=str(D[(D >= A) & (D <= B)].min().date()),
    last=str(D[(D >= A) & (D <= B)].max().date()),
    red_days=int(sum(d in RED for d in D[(D >= A) & (D <= B)])),
    sessions=int(((D >= A) & (D <= B)).sum()),
    n=n,
    sum=x.sum(),
    avg=x.mean(),
    win=(x > 0).mean(),
    p=p,
    double=T.dbl.mean(),
    late=T.late.mean(),
    no5=xs.mean(),
    neighbours=nb_,
    marks="".join("Y" if m else "-" for m in marks),
    verdict=verdict,
    coin_as_good=float((coin >= x.sum()).mean()),
    coin_avg=float(coin.mean() / n),
    as_taught=dict(n=len(base), avg=base.net.mean(), sum=base.net.sum(), win=(base.net > 0).mean()),
    years=T.groupby(T.date.dt.year).net.agg(["size", "sum"]).round(0).T.to_dict(),
)
print(json.dumps(out, indent=1, default=float))
T.to_csv(f"{ROOT}/results/vault_{mode}.csv", index=False)
base[["date", "dir", "net"]].to_csv(f"{ROOT}/results/vault_{mode}_as_taught.csv", index=False)
json.dump(out, open(f"{ROOT}/results/vault_{mode}.json", "w"), default=float, indent=1)
