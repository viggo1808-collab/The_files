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
