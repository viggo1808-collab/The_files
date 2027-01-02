"""What was wrong with it, and what matters. Search years only.

1R = $1,000, so R x 1,000 = dollars a trade on a $100K account at 1% risk.
"""

from core import *
import pickle


def L(y, part="search"):
    return pickle.load(open(f"{ROOT}/results/{part}_{y}.pkl", "rb"))


def real(Z, w=1, tf=1, g=0, b=0, e=1, key="net"):
    z = Z[(w, tf, g)]
    T = z["T"]
    a = (T[:, 1] < 0).astype(int)
    i = np.arange(len(T))
    return z[key][i, a, b, e]


def show(nm, r, g=None):
    r = np.asarray(r, float)
    n = len(r)
    if n < 5:
        print(f"{nm:38s} n {n}")
        return
    t = r.mean() / r.std(ddof=1) * n**0.5
    s = f"{nm:38s} n {n:6d}  avg {1000*r.mean():+8.1f}  win {100*(r>0).mean():5.1f}%  t {t:+5.2f}  sum {1000*r.sum():+12,.0f}"
    if g is not None:
        s += f"  before costs {1000*np.mean(g):+8.1f}"
    print(s)


def frame(y, part="search", w=1, tf=1, g=0):
    Z = L(y, part)
    z = Z[(w, tf, g)]
    T = pd.DataFrame(z["T"], columns=COLS)
    d = T.day.astype(int).values
    a = (T.dir < 0).astype(int).values
    i = np.arange(len(T))
    P = prep(y)
    F = pd.DataFrame(
        dict(
            sym=y,
            group=COST.group[y],
            date=Z["date"][d],
            dir=T.dir,
            net=z["net"][i, a, 0, 1],
            gross=z["gross"][i, a, 0, 1],
            coin=z["net"][i, 1 - a, 0, 1],
            net2w=z["net"][i, a, 1, 1],
            why=z["why"][i, a, 0, 1],
            pre=z["pre"][:, 0],
            red=Z["red"][d],
            big3=Z["big3"][d],
            shock=Z[(w, "sh")][d],
            trend=Z["trend"][d] * T.dir,
            gap=T.gap / T.av,
            kind=T.kind,
            other=T.other,
            risk=T.risk / T.av,
            swage=P["m"][T.c3.astype(int)] - P["m"][T.sw.astype(int)],
            ret=P["m"][T.fill.astype(int)] - P["m"][T.c3.astype(int)],
            min=P["m"][T.fill.astype(int)] - WINS[w][0],
            riskusd=T.risk * P["step"] * P["pv"],
        )
    )
    F["wd"] = F.date.dt.dayofweek
    return F
