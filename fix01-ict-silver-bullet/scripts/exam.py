"""The exam: 2018 to 3 May 2023, opened once. Finalists and marks were frozen before, see FROZEN.sha256."""

from sweep import *
from score import X
from diag import frame
from scipy import stats as st

ALL = SYMS + LATE
k = len(ALL)
F = flat("exam", ALL)
M = F[2]
C = M[:, 3]
G = {key: run(flat("exam", ALL, key), C, k, daily=True) for key in ("net", "net2", "late", "gross")}
d0 = np.searchsorted(pd.bdate_range("2010-06-07", LOCK), SPLIT)
nd = F[3]


def trades(im, v, key="net"):
    """every trade of one version in one market"""
    w, t, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
    OL, OS, M_, _, _ = flat("exam", [ALL[im]], key)
    C_ = M_[:, 3]
    o = b * 5 + e
    q = (M_[:, 1] == (w * 2 + t) * 2 + g) & ((M_[:, 5] >> d) & 1 == 1)
    if s:
        q &= C_ == (1 if s == 1 else -1)
    if r:
        q &= C_ * M_[:, 4] == (1 if r == 1 else -1)
    if c:
        q &= M_[:, 6 + b] == 1
    return np.where(C_ == 1, OL[:, o], OS[:, o])[q], M_[q, 2]


def neigh(v):
    i = list(np.unravel_index(v, SHAPE))
    o = []
    for a in range(9):
        for s in (-1, 1):
            j = i.copy()
            j[a] += s
            if 0 <= j[a] < SHAPE[a]:
                o.append(int(np.ravel_multi_index(j, SHAPE)))
    return o


def judge(x, p, net2, late, nb_pos, m, rank_p):
    n = len(x)
    xs = np.sort(x)[: n - int(np.ceil(0.05 * n))]
    marks = [
        n >= 50 and x.mean() > 0,
        rank_p <= 0.05,
        net2 > 0,
        late > 0,
        xs.mean() > 0 if len(xs) else False,
        nb_pos >= 0.5,
    ]
    return marks, (
        "FIXED"
        if all(marks)
        else ("MAYBE" if marks[0] and marks[2] and marks[3] and marks[4] else "NOT FIXED")
    )


def holm(ps):
    ps = np.array(ps)
    o = np.argsort(ps)
    adj = np.empty(len(ps))
    run_ = 0
    for r, i in enumerate(o):
        run_ = max(run_, (len(ps) - r) * ps[i])
        adj[i] = min(1, run_)
    return adj


fin = pd.read_csv(ROOT + "/results/finalists.csv")
fin = fin[fin.t > -90].copy()
rows = []
for _, f in fin.iterrows():
    im = ALL.index(f.sym)
    v = int(f.v)
    x, _ = trades(im, v)
    n = len(x)
    assert n == G["net"][0][im, v]
    p = 1 - st.t.cdf(x.mean() / x.std(ddof=1) * n**0.5, n - 1) if n > 2 else 1.0
    g = lambda key: 1000 * G[key][1][im, v] / max(1, G[key][0][im, v])
    nb_ = neigh(v)
    nn = G["net"][0][im, nb_]
    ns = G["net"][1][im, nb_]
    rows.append(
        dict(
            sym=f.sym,
            v=v,
            s_n=f.n,
            s_avg=f.avg,
            s_t=f.t,
            n=n,
            avg=1000 * x.mean(),
            win=(x > 0).mean(),
            p=p,
            gross=g("gross"),
            dbl=g("net2"),
            late=g("late"),
            nb=(ns > 0)[nn > 0].mean(),
            no5=1000 * np.sort(x)[: n - int(np.ceil(0.05 * n))].mean(),
            sum=1000 * x.sum(),
            x=x,
        )
    )
E2 = pd.DataFrame(rows)
E2["holm"] = holm(E2.p)
ver = [judge(r.x, r.p, r.dbl, r.late, r.nb, len(E2), r.holm) for r in E2.itertuples()]
E2["marks"] = ["".join("Y" if a else "-" for a in m) for m, _ in ver]
E2["verdict"] = [b for _, b in ver]
print("DOOR 2\n", E2.drop(columns="x").round(3).to_string())
print(
    "made money in the exam:",
    (E2.avg > 0).sum(),
    "of",
    len(E2),
    "| mean result search %.1f exam %.1f" % (E2.s_avg.mean(), E2.avg.mean()),
    E2.verdict.value_counts().to_dict(),
)
r = E2[E2.sym == "NQ"].iloc[0]
print(
    "DOOR 1 NQ",
    name(r.v),
    "n",
    r.n,
    "avg %.1f p %.3f" % (r.avg, r.p),
    judge(r.x, r.p, r.dbl, r.late, r.nb, 1, r.p),
)
E2.drop(columns="x").to_csv(ROOT + "/results/exam_door2.csv", index=False)

# door 3: one version for all markets
v = json.load(open(ROOT + "/results/onerule.json"))["v"]
xs = [trades(i, v)[0] for i in range(k)]
x = np.concatenate(xs)
D = G["net"][3][d0:, v]
t = D.mean() / D.std(ddof=1) * len(D) ** 0.5
p = 1 - st.t.cdf(t, len(D) - 1)
g = lambda key: 1000 * G[key][1][:, v].sum() / G[key][0][:, v].sum()
nb_ = neigh(v)
npos = np.mean([G["net"][1][:, j].sum() > 0 for j in nb_])
print(
    "DOOR 3",
    name(v),
    "n",
    len(x),
    "avg %.1f t %.2f p %.3f gross %.1f dbl %.1f late %.1f no5 %.1f neighbours %.2f"
    % (
        1000 * x.mean(),
        t,
        p,
        g("gross"),
        g("net2"),
        g("late"),
        1000 * np.sort(x)[: len(x) - int(np.ceil(0.05 * len(x)))].mean(),
        npos,
    ),
    judge(x, p, g("net2"), g("late"), npos, 1, p),
)

# door 4: the weighted score
B = pd.concat([frame(y, "exam") for y in SYMS], ignore_index=True)
B.to_pickle(ROOT + "/results/diag_exam.pkl")
z = np.load(ROOT + "/results/score.npz")
s = np.c_[np.ones(len(B)), X(B)] @ z["b"]
kk = s > z["cut"]
q = B[kk]
dd = q.groupby("date").net.sum()
t = q.net.mean() / q.net.std() * len(q) ** 0.5
print(
    "DOOR 4 score: n",
    kk.sum(),
    "avg %.1f before costs %.1f t %.2f; all trades avg %.1f"
    % (1000 * q.net.mean(), 1000 * q.gross.mean(), t, 1000 * B.net.mean()),
    "double costs %.1f" % (1000 * (2 * q.net - q.gross).mean()),
)

# how did all the other versions do
n, s_, _, _ = G["net"]
S = np.load(ROOT + "/results/search.npz")
ii = np.arange(len(SYMS))
el = (S["n"] >= 100) & (n[ii] >= 50)
good = el & (S["s"] > 0)
print(
    "versions profitable in search",
    good.sum(),
    "of those profitable in exam %.1f%%" % (100 * (s_[ii][good] > 0).mean()),
    "| all others %.1f%%" % (100 * (s_[ii][el & ~good] > 0).mean()),
)
json.dump(
    dict(
        n_good=int(good.sum()),
        still=float((s_[ii][good] > 0).mean()),
        others=float((s_[ii][el & ~good] > 0).mean()),
    ),
    open(ROOT + "/results/field.json", "w"),
)
np.savez_compressed(ROOT + "/results/exam.npz", n=n, s=s_, g=G["gross"][1])
