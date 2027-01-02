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


if __name__ == "__main__":
    allF = [frame(y) for y in SYMS]
    A = pd.concat(allF, ignore_index=True)
    A.to_pickle(ROOT + "/results/diag_search.pkl")
    for nm, F in [("NQ", A[A.sym == "NQ"]), ("ALL 37", A)]:
        print("=====", nm)
        show("original", F.net, F.gross)
        show("coin picks direction", (F.net + F.coin) / 2)
        show("opposite", F.coin)
        show("long only", F.net[F.dir > 0], F.gross[F.dir > 0])
        show("short only", F.net[F.dir < 0], F.gross[F.dir < 0])
        show("coin long", pd.concat([F.net[F.dir > 0], F.coin[F.dir < 0]]))
        print(
            "   costs: share of risk, median %.3f mean %.3f; median risk $%.0f"
            % (F.pre.median(), F.pre.mean(), F.riskusd.median())
        )
        for lo, hi in [(0, 0.02), (0.02, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.5), (0.5, 9e9)]:
            show(
                f"  cost {lo:.0%}-{hi:.0%} of risk",
                F.net[(F.pre >= lo) & (F.pre < hi)],
                F.gross[(F.pre >= lo) & (F.pre < hi)],
            )
        show("stop twice as wide", F.net2w)
        for c, lab in [("red", "red folder"), ("big3", "CPI/jobs/Fed"), ("shock", "shock")]:
            k = F[c].astype(bool)
            show("only " + lab, F.net[k], F.gross[k])
            show("without " + lab, F.net[~k], F.gross[~k])
        show("with trend", F.net[F.trend > 0], F.gross[F.trend > 0])
        show("against trend", F.net[F.trend < 0], F.gross[F.trend < 0])
        show("big gap", F.net[F.gap >= 1], F.gross[F.gap >= 1])
        show("small gap", F.net[F.gap < 1], F.gross[F.gap < 1])
        for k, l in enumerate(["overnight level", "yesterday level", "half hour before"]):
            show(l, F.net[F.kind == k], F.gross[F.kind == k])
        show("both sides swept", F.net[F.other == 1], F.gross[F.other == 1])
        show("one side", F.net[F.other == 0], F.gross[F.other == 0])
        for lo, hi in [(0, 10), (10, 30), (30, 99)]:
            show(
                f"sweep age {lo}-{hi}",
                F.net[(F.swage >= lo) & (F.swage < hi)],
                F.gross[(F.swage >= lo) & (F.swage < hi)],
            )
        show("retest within 5 min", F.net[F.ret <= 5], F.gross[F.ret <= 5])
        show("retest later", F.net[F.ret > 5], F.gross[F.ret > 5])
        for q in range(4):
            show(f"minute {q*15}-{q*15+15}", F.net[(F["min"] // 15) == q], F.gross[(F["min"] // 15) == q])
        for q in range(5):
            show("Mon Tue Wed Thu Fri".split()[q], F.net[F.wd == q], F.gross[F.wd == q])
    g = A.groupby("sym").agg(
        n=("net", "size"),
        net=("net", "mean"),
        gross=("gross", "mean"),
        pre=("pre", "median"),
        L=("net", lambda s: s[A.dir[s.index] > 0].mean()),
        S=("net", lambda s: s[A.dir[s.index] < 0].mean()),
    )
    print(
        (g.assign(**{k: 1000 * g[k] for k in ["net", "gross", "L", "S"]}).round(2))
        .sort_values("net")
        .to_string()
    )
