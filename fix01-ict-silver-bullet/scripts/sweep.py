"""The hunt: 15,120 versions in 37 markets on the search years, then again with a coin picking every direction.

sweep.py 1000   number of coin hunts
"""

import sys
from core import *
import pickle
import time
import json

W3 = ["3-4", "10-11", "14-15"]
TF = [1, 5]
GAP = ["any", "big"]
ST = ["taught", "2x"]
SIDE = ["both", "long", "short"]
DAYS = ["all", "no_red", "no_big3", "red_only", "no_shock", "shock_only", "no_red_no_shock"]
TR = ["ignored", "with", "against"]
CO = ["all", "max10"]
SHAPE = (3, 2, 2, 2, 5, 3, 7, 3, 2)
NV = int(np.prod(SHAPE))
assert NV == 15120


def name(v):
    w, t, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
    return dict(
        window=W3[w],
        tf=TF[t],
        gap=GAP[g],
        stop=ST[b],
        exit=EXITS[e],
        side=SIDE[s],
        days=DAYS[d],
        trend=TR[r],
        cost=CO[c],
    )


def flat(part, syms, key="net"):
    """all trades in one table: result if long, result if short, and what is known before the entry"""
    OL = []
    OS = []
    M = []
    dates = pd.bdate_range("2010-06-07", LOCK)
    di = {d: i for i, d in enumerate(dates)}
    grp = sorted(COST.group.unique())
    for im, y in enumerate(syms):
        Z = pickle.load(open(f"{ROOT}/results/{part}_{y}.pkl", "rb"))
        dd = np.array([di.get(x, -1) for x in Z["date"]])
        for w in range(3):
            for it, tf in enumerate(TF):
                for g in range(2):
                    z = Z[(w, tf, g)]
                    T = z["T"]
                    n = len(T)
                    if not n:
                        continue
                    d = T[:, 0].astype(int)
                    rd = Z["red"][d]
                    b3 = Z["big3"][d]
                    sh = Z[(w, "sh")][d]
                    bits = 1 + 2 * (~rd) + 4 * (~b3) + 8 * rd + 16 * (~sh) + 32 * sh + 64 * ((~rd) & (~sh))
                    OL.append(z[key][:, 0].reshape(n, 10))
                    OS.append(z[key][:, 1].reshape(n, 10))
                    M.append(
                        np.c_[
                            np.full(n, im),
                            np.full(n, (w * 2 + it) * 2 + g),
                            dd[d],
                            T[:, 1],
                            Z["trend"][d],
                            bits,
                            z["pre"][:, 0] <= 0.10,
                            z["pre"][:, 1] <= 0.10,
                            np.full(n, grp.index(COST.group[y])),
                            np.full(n, w),
                        ].astype(np.int64)
                    )
    return np.concatenate(OL), np.concatenate(OS), np.concatenate(M), len(dates), len(grp)


@nb.njit(cache=True)
def acc(OL, OS, M, C, n, s, q, nd, daily, D):
    """number, sum and sum of squares per market and version, plus the total per day if daily"""
    for i in range(len(M)):
        im, en, dy, _, tr, bits, c1, c2, _, _ = M[i]
        L = C[i] == 1
        sd = 1 if L else 2
        t = C[i] * tr
        rr = 1 if t > 0 else (2 if t < 0 else 0)
        for o in range(10):
            x = OL[i, o] if L else OS[i, o]
            if np.isnan(x):
                continue
            cf = c1 if o < 5 else c2
            base = en * 10 + o
            for si in (0, sd):
                for dz in range(7):
                    if not (bits >> dz) & 1:
                        continue
                    for j in range(2 if rr > 0 else 1):
                        r = rr if j else 0
                        for c in range(cf + 1):
                            v = (((base * 3 + si) * 7 + dz) * 3 + r) * 2 + c
                            n[im, v] += 1
                            s[im, v] += x
                            q[im, v] += x * x
                            if daily:
                                D[dy, v] += x


def run(F, C, k, daily=True):
    OL, OS, M, nd, _ = F
    n = np.zeros((k, NV), np.int32)
    s = np.zeros((k, NV))
    q = np.zeros((k, NV))
    D = np.zeros((nd if daily else 1, NV), np.float32)
    acc(OL, OS, M, C, n, s, q, nd, daily, D)
    return n, s, q, D


def tval(n, s, q, mn=100):
    with np.errstate(all="ignore"):
        m = s / n
        sd = np.sqrt((q - n * m * m) / (n - 1))
        t = m / sd * np.sqrt(n)
    return np.where(n >= mn, t, -99.0)


def tday(n, D, lo, hi, mn=100):
    X = D[lo:hi]
    N = hi - lo
    with np.errstate(all="ignore"):
        t = X.mean(0) / X.std(0, ddof=1) * np.sqrt(N)
    return np.where(n.sum(0) >= mn, t, -99.0)


if __name__ == "__main__":
    t0 = time.time()
    F = flat("search", SYMS)
    M = F[2]
    k = len(SYMS)
    print("rows", len(M), "%.0fs" % (time.time() - t0))
    hi = np.searchsorted(pd.bdate_range("2010-06-07", LOCK), SPLIT)
    n, s, q, D = run(F, M[:, 3], k)
    T = tval(n, s, q)
    TD = tday(n, D, 0, hi)
    print("%.0fs" % (time.time() - t0))
    np.savez_compressed(ROOT + "/results/search.npz", n=n, s=s, q=q, T=T, TD=TD)
    el = n >= 100
    print(
        "versions with 100+ trades",
        el.sum(),
        "of",
        k * NV,
        "| profitable",
        (el & (s > 0)).sum(),
        "%.1f%%" % (100 * (el & (s > 0)).sum() / el.sum()),
    )
    top = []
    for im, y in enumerate(SYMS):
        v = T[im].argmax()
        top.append(
            dict(sym=y, v=int(v), n=int(n[im, v]), avg=1000 * s[im, v] / n[im, v], t=T[im, v], **name(v))
        )
    top = pd.DataFrame(top).sort_values("t", ascending=False)
    print(top.to_string())
    top.to_csv(ROOT + "/results/finalists.csv", index=False)
    v = TD.argmax()
    print(
        "ONE RULE",
        v,
        name(v),
        "n",
        n[:, v].sum(),
        "avg %.1f" % (1000 * s[:, v].sum() / n[:, v].sum()),
        "t",
        TD[v],
    )
    json.dump(
        dict(
            v=int(v),
            **name(v),
            n=int(n[:, v].sum()),
            avg=1000 * s[:, v].sum() / n[:, v].sum(),
            t=float(TD[v]),
        ),
        open(ROOT + "/results/onerule.json", "w"),
    )
    K = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    rng = np.random.default_rng(20270101)
    nd, ng = F[3], F[4]
    rec = []
    for r in range(K):
        coin = rng.integers(0, 2, (ng, nd, 3)) * 2 - 1
        C = coin[M[:, 8], M[:, 2], M[:, 9]]
        n2, s2, q2, D2 = run(F, C, k)
        T2 = tval(n2, s2, q2)
        TT = tday(n2, D2, 0, hi)
        e2 = n2 >= 100
        rec.append(
            [T2[SYMS.index("NQ")].max(), T2.max(), TT.max(), (e2 & (s2 > 0)).sum() / e2.sum(), *T2.max(1)]
        )
        if r in (0, 9):
            print(r, "%.0fs" % (time.time() - t0), flush=True)
    rec = np.array(rec)
    np.save(ROOT + "/results/coin_hunts.npy", rec)
    nq = T[SYMS.index("NQ")].max()
    print(
        "NQ best t %.2f; coin hunts as good: %.1f%% (median %.2f)"
        % (nq, 100 * (rec[:, 0] >= nq).mean(), np.median(rec[:, 0]))
    )
    print(
        "best anywhere t %.2f; coin as good %.1f%% (median %.2f)"
        % (T.max(), 100 * (rec[:, 1] >= T.max()).mean(), np.median(rec[:, 1]))
    )
    print(
        "one rule t %.2f; coin %.1f%% (median %.2f)"
        % (TD.max(), 100 * (rec[:, 2] >= TD.max()).mean(), np.median(rec[:, 2]))
    )
    print("share profitable: real %.3f coin %.3f" % ((el & (s > 0)).sum() / el.sum(), rec[:, 3].mean()))
    print("%.0fs" % (time.time() - t0))
