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
