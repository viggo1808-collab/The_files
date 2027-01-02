"""After the exam: luck of the 36 finalists, the Dow version in other markets, and the weights again.

Nothing is chosen here.
"""

from sweep import *
from score import X, ING
from diag import show

ALL = SYMS + LATE
F = flat("exam", ALL)
M = F[2]
F2 = flat("exam", ALL, "net2")
k = len(ALL)
fin = pd.read_csv(ROOT + "/results/finalists.csv")
fin = fin[fin.t > -90]


def pick(M_, v, im, C_):
    w, t, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
    q = (M_[:, 0] == im) & (M_[:, 1] == (w * 2 + t) * 2 + g) & ((M_[:, 5] >> d) & 1 == 1)
    if s:
        q &= C_ == (1 if s == 1 else -1)
    if r:
        q &= C_ * M_[:, 4] == (1 if r == 1 else -1)
    if c:
        q &= M_[:, 6 + b] == 1
    return q, b * 5 + e


rng = np.random.default_rng(5)
res = []
pre = []
for _, f in fin.iterrows():
    v = int(f.v)
    im = ALL.index(f.sym)
    w, t, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
    q = (M[:, 0] == im) & (M[:, 1] == (w * 2 + t) * 2 + g)
    pre.append((v, im, M[q], F[0][q], F[1][q], F2[0][q], F2[1][q]))
for it in range(2000):
    coin = rng.integers(0, 2, (F[4], F[3], 3)) * 2 - 1
    pos = 0
    may = 0
    for v, im, m, OL, OS, OL2, OS2 in pre:
        C = coin[m[:, 8], m[:, 2], m[:, 9]]
        q, o = pick(m, v, im, C)
        x = np.where(C == 1, OL[:, o], OS[:, o])[q]
        y = np.where(C == 1, OL2[:, o], OS2[:, o])[q]
        n = len(x)
        if n < 5:
            continue
        p = x.mean() > 0
        pos += p
        if p and n >= 50 and y.mean() > 0 and np.sort(x)[: n - int(np.ceil(0.05 * n))].mean() > 0:
            may += 1
    res.append((pos, may))
res = np.array(res)
print(
    "coin on the same 36 versions, exam: profitable on average %.1f (5%%-95%%: %d-%d), maybes (without the late test) on average %.2f, at least one %.0f%%"
    % (
        res[:, 0].mean(),
        *np.quantile(res[:, 0], [0.05, 0.95]),
        res[:, 1].mean(),
        100 * (res[:, 1] >= 1).mean(),
    )
)
Fs = flat("search", SYMS)
ymv = 7835
nqv = 13549
for nm, v in [("the Dow version", ymv), ("the NQ version", nqv)]:
    print("==", nm, name(v))
    for y in ["YM", "ES", "NQ", "EMD", "RTY", "NKD", "GC", "CL", "6E", "ZN"]:
        o = []
        for part, Fx, sy in (("search", Fs, SYMS), ("exam", F, ALL)):
            if y not in sy:
                continue
            m = Fx[2]
            q, oo = pick(m, v, sy.index(y), m[:, 3])
            x = np.where(m[:, 3] == 1, Fx[0][:, oo], Fx[1][:, oo])[q]
            o.append(
                f"{part}: n {len(x)} avg {1000*x.mean():+.0f} t {x.mean()/x.std(ddof=1)*len(x)**.5:+.2f}"
            )
        print(y, " | ".join(o))
m = F[2]
q, oo = pick(m, ymv, ALL.index("YM"), m[:, 3])
x = np.where(m[:, 3] == 1, F[0][:, oo], F[1][:, oo])[q]
dts = pd.bdate_range("2010-06-07", LOCK)[m[q, 2]]
s = pd.Series(1000 * x, dts)
print(s.groupby(s.index.year).agg(["size", "sum"]).round(0).T.to_string())
e = s.cumsum()
print(
    "worst drop",
    (e - e.cummax().clip(lower=0)).min(),
    "winners %.3f" % (s > 0).mean(),
    "long",
    m[q, 3].tolist().count(1),
    s[m[q, 3] == 1].mean(),
    s[m[q, 3] == -1].mean(),
)
s.to_csv(ROOT + "/results/ym_exam.csv")
q, oo = pick(Fs[2], ymv, SYMS.index("YM"), Fs[2][:, 3])
x2 = np.where(Fs[2][:, 3] == 1, Fs[0][:, oo], Fs[1][:, oo])[q]
s2 = pd.Series(1000 * x2, pd.bdate_range("2010-06-07", LOCK)[Fs[2][q, 2]])
s2.to_csv(ROOT + "/results/ym_search.csv")
b5 = s.sort_values(ascending=False)
print("best 5 trades share", b5.head(5).sum() / s.sum())

# the weights again, now on the exam years
B = pd.read_pickle(ROOT + "/results/diag_exam.pkl")
A = pd.read_pickle(ROOT + "/results/diag_search.pkl")


def fit(A):
    x = np.c_[np.ones(len(A)), X(A)]
    y = A.net.values.astype(float)
    b, *_ = np.linalg.lstsq(x, y, rcond=None)
    e = y - x @ b
    days = (
        A.date.values.astype("datetime64[D]").astype(int) * 10 + A.group.astype("category").cat.codes.values
    )
    I = np.linalg.inv(x.T @ x)
    S = pd.DataFrame(x * e[:, None]).groupby(days).sum().values
    return b, b / np.sqrt(np.diag(I @ (S.T @ S) @ I))


b1, t1 = fit(A)
b2, t2 = fit(B)
print(pd.DataFrame(dict(i=["base"] + ING, s=1000 * b1, ts=t1, e=1000 * b2, te=t2)).round(1).to_string())
pd.DataFrame(dict(i=["base"] + ING, s=1000 * b1, ts=t1, e=1000 * b2, te=t2)).to_csv(
    ROOT + "/results/weights.csv", index=False
)
for nm, G in [
    ("NQ exam", B[B.sym == "NQ"]),
    ("ALL exam", B),
    ("NQ both", pd.concat([A[A.sym == "NQ"], B[B.sym == "NQ"]])),
    ("ALL both", pd.concat([A, B])),
]:
    print("=====", nm)
    show("original", G.net, G.gross)
    show("opposite", G.coin)
    show("long", G.net[G.dir > 0], G.gross[G.dir > 0])
    show("short", G.net[G.dir < 0], G.gross[G.dir < 0])
    show("no red", G.net[~G.red], G.gross[~G.red])
    show("red", G.net[G.red], G.gross[G.red])
    show("no shock", G.net[~G.shock])
    show("shock", G.net[G.shock])
    show("cost<=5%", G.net[G.pre <= 0.05], G.gross[G.pre <= 0.05])
    print(
        "  cost share mean %.3f median %.3f" % (G.pre.mean(), G.pre.median()),
        "median risk $",
        G.riskusd.median(),
    )
