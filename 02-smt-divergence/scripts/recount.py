"""The five chart setups recalculated from start to finish by the plain-Python version (check_engine.day), all sessions, own cost sums."""
import sys, re; sys.path.insert(0, 'scripts'); from multiprocessing import Pool
src = open('scripts/check_engine.py').read(); from core import *; exec(src[src.index('def day('):src.index('M = Market(A, B); bad')])
A, B = load()
def work(s):
    out = []
    for setup in range(1, 6):
        for side in (-1, 1):
            for sig, st, ent, tin, why, tout, ex in day(A[s], B[s], side, setup):
                if tin is None or (setup == 1 and st == 'NONE'): continue
                pts = (ent - ex) if side < 0 else (ex - ent); out.append((setup, s, st, sig, side, tin, ent, why, pts))
    return out
if __name__ == '__main__':
    with Pool(2) as p: r = [x for y in p.imap(work, range(len(A)), chunksize=20) for x in y]
    d = pd.DataFrame(r, columns=['setup', 's', 'st', 'sig', 'dir', 'tin', 'ent', 'why', 'pts']); m = pickle.load(open('data/main.pkl', 'rb'))['trades']
    for k in range(1, 6):
        q = d[d.setup == k].copy(); e = m[NAMES[k]]; slip = np.where(q.why == 'target', 0, 1) + (k == 1); q['usd'] = q.pts*20 - slip*5 - 5; z = q.merge(e[['s', 'sig', 'dir', 'risk', 'usd', 'Rn', 'smt']], on=['s', 'sig', 'dir'], suffixes=('', '_e')); q['smt'] = q.st.isin(['SMT_N', 'SMT_E'])
        R = z.usd/(z.risk*20); y = z.st.isin(['SMT_N', 'SMT_E']); print(NAMES[k], 'trades', len(q), len(e), '| dollars', round(q.usd.sum(), 2), round(e.usd.sum(), 2), '| SMT R', round(R[y].mean(), 5), round(e.Rn[e.smt].mean(), 5), '| without', round(R[~y].mean(), 5), round(e.Rn[~e.smt].mean(), 5), '| labels equal', bool((y == z.smt).all()))
