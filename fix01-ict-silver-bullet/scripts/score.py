"""Door 4, what should weigh more: a straight line over the 15 ingredients, all markets, search years."""

from diag import *

ING = [
    "long",
    "with the trend",
    "red folder",
    "CPI/jobs/Fed",
    "shock day",
    "big gap",
    "cost share (per 10%)",
    "level: yesterday",
    "level: overnight",
    "fresh sweep (<10 min)",
    "fast retest (<=5 min)",
    "both sides swept",
    "first half hour",
    "Monday",
    "Friday",
]


def X(F):
    return np.column_stack(
        [
            F.dir > 0,
            F.trend > 0,
            F.red,
            F.big3,
            F.shock,
            F.gap >= 1,
            F.pre * 10,
            F.kind == 1,
            F.kind == 0,
            F.swage < 10,
            F.ret <= 5,
            F.other == 1,
            F["min"] < 30,
            F.wd == 0,
            F.wd == 4,
        ]
    ).astype(float)


if __name__ == "__main__":
    A = pd.read_pickle(ROOT + "/results/diag_search.pkl")
    x = np.c_[np.ones(len(A)), X(A)]
    y = A.net.values.astype(float)
    b, *_ = np.linalg.lstsq(x, y, rcond=None)
    e = y - x @ b
    days = (
        A.date.values.astype("datetime64[D]").astype(int) * 10 + A.group.astype("category").cat.codes.values
    )  # errors clustered by day and group
    XtX = np.linalg.inv(x.T @ x)
    S = pd.DataFrame(x * e[:, None]).groupby(days).sum().values
    V = XtX @ (S.T @ S) @ XtX
    se = np.sqrt(np.diag(V))
    sc = x @ b
    cut = np.quantile(sc, 0.8)
    tab = pd.DataFrame(dict(ingredient=["base"] + ING, dollars=1000 * b, t=b / se, share=x.mean(0)))
    print(tab.round(2).to_string())
    print("cut", cut)
    k = sc > cut
    print(
        "top fifth in the search years: n",
        k.sum(),
        "avg %.1f" % (1000 * y[k].mean()),
        "before costs %.1f" % (1000 * A.gross[k].mean()),
        "cost share %.3f" % A.pre[k].mean(),
    )
    tab.to_csv(ROOT + "/results/score_search.csv", index=False)
    np.savez(ROOT + "/results/score.npz", b=b, cut=cut)
    k = (A.sym == "NQ") & (sc > cut)
    print("NQ part", k.sum(), 1000 * y[k].mean())
