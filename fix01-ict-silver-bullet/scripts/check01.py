"""Same trades as file 01? Original rules on NQ, limit orders filled on a touch like in file 01."""

from core import *
import time

t = time.time()
P = prep("NQ")
T, _ = find(P, 1, 1, 0, through=0)
pts, xb, why = walk(P, T, T[:, 1], 1, "2R", through=0)
print("time %.1f" % (time.time() - t), len(T), "trades")
A = pd.DataFrame(T, columns=COLS)
A["sess"] = P["date"][A.day.astype(int)]
A["pts"] = pts * P["step"]
A["ent"] = A.entry * P["step"]
A["tin"] = P["m"][A.fill.astype(int)]
A["why"] = why
B = pd.read_csv(ROOT + "/../01-ict-silver-bullet/results/out_base_trades.csv", parse_dates=["sess"])
B = B[B.sess <= "2023-05-03"]
M = B.merge(A, on="sess", how="outer", suffixes=("_b", "_a"), indicator=True)
print(M._merge.value_counts().to_dict())
k = M[M._merge == "both"]
same = (k.dir_a == k.dir_b) & (k.entry_b.sub(k.ent).abs() < 1e-6) & (k.pts_a.sub(k.pts_b).abs() < 1e-6)
print("same dir/entry/result", same.sum(), "of", len(k))
print(
    k[~same][
        ["sess", "dir_b", "dir_a", "entry_b", "ent", "pts_b", "pts_a", "t_in", "tin", "why_b", "why_a"]
    ]
    .head(12)
    .to_string()
)
print("B only", M[M._merge == "left_only"].sess.dt.date.astype(str).tolist()[:60])
print("A only", M[M._merge == "right_only"].sess.dt.date.astype(str).tolist()[:20])
