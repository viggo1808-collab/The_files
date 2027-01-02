"""One change at a time, prop accounts and profit curves. Nothing is chosen here."""

from sweep import *
import json

Z = np.load(ROOT + "/results/search.npz")
E = np.load(ROOT + "/results/exam.npz")
ALL = SYMS + LATE
nq = SYMS.index("NQ")
base = [1, 0, 0, 0, 1, 0, 0, 0, 0]


def vid(i):
    return int(np.ravel_multi_index(i, SHAPE))


knobs = [
    ("as taught", {}),
    ("long only", {5: 1}),
    ("short only", {5: 2}),
    ("no red folder days", {6: 1}),
    ("no CPI, jobs, Fed days", {6: 2}),
    ("red folder days only", {6: 3}),
    ("no shock days", {6: 4}),
    ("shock days only", {6: 5}),
    ("with the trend", {7: 1}),
    ("against the trend", {7: 2}),
    ("big gaps only", {2: 1}),
    ("5-minute candles", {1: 1}),
    ("London, 3 to 4", {0: 0}),
    ("afternoon, 2 to 3", {0: 2}),
    ("target 1R", {4: 0}),
    ("target 3R", {4: 2}),
    ("break-even at 1R", {4: 3}),
    ("no target, hold to close", {4: 4}),
    ("stop twice as wide", {3: 1}),
    ("only when costs are small", {8: 1}),
]
T = []
for nm, ch in knobs:
    i = base.copy()
    for a, b in ch.items():
        i[a] = b
    v = vid(i)
    f = lambda n, s: 1000 * s / max(n, 1)
    T.append(
        dict(
            knob=nm,
            nq_s=f(Z["n"][nq, v], Z["s"][nq, v]),
            nq_sn=int(Z["n"][nq, v]),
            nq_e=f(E["n"][nq, v], E["s"][nq, v]),
            nq_en=int(E["n"][nq, v]),
            nq_all=f(Z["n"][nq, v] + E["n"][nq, v], Z["s"][nq, v] + E["s"][nq, v]),
            all_s=f(Z["n"][:, v].sum(), Z["s"][:, v].sum()),
            all_e=f(E["n"][:37, v].sum(), E["s"][:37, v].sum()),
            all_n=int(Z["n"][:, v].sum() + E["n"][:37, v].sum()),
        )
    )
t = pd.DataFrame(T)
print(t.round(1).to_string())
t.to_csv(ROOT + "/results/knobs.csv", index=False)


# two-step $100K challenge, same as files 02 and 03: +10,000, then +5,000. Out at -10,000, or -5,000 in a day
def challenge(s, p, i, T1=10000, T2=5000, DD=10000, DAY=5000):
    N = len(s)
    for TT in (T1, T2):
        eq = 0.0
        day = -1
        d0 = 0.0
        nd = 0
        while True:
            if i >= N:
                return 0, i
            if s[i] != day:
                day, d0 = s[i], eq
                nd += 1
            eq += p[i]
            i += 1
            if eq <= -DD or eq - d0 <= -DAY:
                return -1, i
            if eq >= TT and nd >= 4:
                break
        while i < N and s[i] == day:
            i += 1
    return 1, i


def straight(s, p):
    i = 0
    b = w = l = 0
    while i < len(s):
        a, j = challenge(s, p, i)
        b += 1
        w += a == 1
        l += a == -1
        while j < len(s) and s[j] == s[j - 1]:
            j += 1
        i = j
    return b, w, l


FS, FE = flat("search", SYMS), flat("exam", ALL)
dates = pd.bdate_range("2010-06-07", LOCK)


def series(y, v):
    o = []
    for F, sy in ((FS, SYMS), (FE, ALL)):
        if y not in sy:
            continue
        m = F[2]
        w, t_, g, b, e, s, d, r, c = np.unravel_index(v, SHAPE)
        C = m[:, 3]
        q = (m[:, 0] == sy.index(y)) & (m[:, 1] == (w * 2 + t_) * 2 + g) & ((m[:, 5] >> d) & 1 == 1)
        if s:
            q &= C == (1 if s == 1 else -1)
        if r:
            q &= C * m[:, 4] == (1 if r == 1 else -1)
        if c:
            q &= m[:, 6 + b] == 1
        x = np.where(C == 1, F[0][:, b * 5 + e], F[1][:, b * 5 + e])[q]
        o.append(pd.Series(1000 * x.astype(float), dates[m[q, 2]]))
    return pd.concat(o).sort_index()


out = {}
for nm, y, v in [
    ("NQ as taught", "NQ", vid(base)),
    ("NQ best version", "NQ", 13549),
    ("Dow version", "YM", 7835),
    ("Dow as taught", "YM", vid(base)),
]:
    s = series(y, v)
    b = straight((s.index - pd.Timestamp("2010-01-01")).days.values, s.values)
    out[nm] = dict(
        n=len(s),
        sum=s.sum(),
        avg=s.mean(),
        win=(s > 0).mean(),
        bought=b[0],
        passed=b[1],
        blown=b[2],
        years=s.groupby(s.index.year).sum().round(0).to_dict(),
    )
    print(nm, out[nm])
    s.to_csv(f"{ROOT}/results/curve_{nm.replace(' ','_')}.csv")
tot = dict(b=0, w=0, l=0)
for y in SYMS:
    s = series(y, vid(base))
    b = straight((s.index - pd.Timestamp("2010-01-01")).days.values, s.values)
    tot["b"] += b[0]
    tot["w"] += b[1]
    tot["l"] += b[2]
print("as taught, all 37 markets: bought, passed, blown", tot)
out["all37"] = tot
json.dump(out, open(ROOT + "/results/accounts.json", "w"))

# all 36 finalists added up
fin = pd.read_csv(ROOT + "/results/finalists.csv")
fin = fin[fin.t > -90]
cur = {f.sym: series(f.sym, int(f.v)) for _, f in fin.iterrows()}
pd.to_pickle(cur, ROOT + "/results/finalist_curves.pkl")
S = pd.concat(cur.values()).sort_index()
print(
    "36 finalists together: search %.0f exam %.0f" % (S[:"2017"].sum(), S["2018":].sum()),
    len(S[:"2017"]),
    len(S["2018":]),
    "avg per trade %.1f / %.1f" % (S[:"2017"].mean(), S["2018":].mean()),
)
n, s = Z["n"], Z["s"]
el = n >= 100
print("versions in total", n.size, "with 100+", el.sum(), "profitable", (el & (s > 0)).sum())
print("NQ with 100+", el[nq].sum(), "profitable", (el[nq] & (s[nq] > 0)).sum())
q = Z["s"].sum(0)
nn = Z["n"].sum(0)
w = E["s"][:37].sum(0)
wn = E["n"][:37].sum(0)
k = nn >= 1000
print(
    "settings with 1000+ trades over all markets",
    k.sum(),
    "profitable in search",
    (k & (q > 0)).sum(),
    "best avg",
    1000 * (q[k] / nn[k]).max(),
)
