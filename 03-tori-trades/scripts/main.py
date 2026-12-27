"""Her three setups on NQ and ES, random entries."""
import sys; sys.path.insert(0, 'scripts'); from core import *
def every_bar(M, kind):
    """what happens if you enter on any bar, either side, with the same safety line and exits"""
    n = M.n; ev = np.zeros((2*n, 8)); ev[:, 0] = np.repeat(np.arange(n), 2); ev[:, 1] = np.tile([0, 1], n)
    M.raw = False; return M.trades(ev=ev, all=1, hard=1. if kind == 'Bounce' else 0., mmin=3)
def random_entries(M, x, kind, runs=2000, seed=7):
    f = every_bar(M, kind); g = np.random.default_rng(seed); by = {s: (z.b0.values, z.m0.values, z.m1.values, z.usd.values) for s, z in f.groupby('side')}; ls = (x.side > 0).mean(); N = len(x); out = []
    tab = {s: (dict(zip(v[0], range(len(v[0])))), v) for s, v in by.items()}; bars = np.array(sorted(set(f.b0))); b2 = {int(b): i for i, b in enumerate(bars)}
    st = M.b['st']; pr = N/len(bars)*1.6
    def one(p):
        busy = -1; r = []; t = np.nonzero(g.random(len(bars)) < p)[0]
        for i in t:
            b = bars[i]; s = 1 if g.random() < ls else -1; k = tab[s][0].get(b)
            if k is None: continue
            _, m0, m1, u = tab[s][1]
            if m0[k] <= busy: continue
            r.append(u[k]); busy = m1[k]
        return r
    for _ in range(6): m = np.mean([len(one(pr)) for _ in range(12)]); pr = min(.95, pr*N/m)      # same number of trades on average
    cnt = []
    for _ in range(runs): r = one(pr); out.append(np.mean(r)); cnt.append(len(r))
    return np.array(out), np.mean(cnt)
if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 40); rows = []; keep = {}; MK = {i: Mkt(i) for i in ('nq', 'es')}
    for i, M in MK.items():
        for nm, kw in {**SETUPS, 'Bounce, first version': FIRST_BOUNCE}.items(): x = M.trades(**kw); keep[(i, nm)] = x; rows.append(dict(market=i, setup=nm, **stat(x)))
    t = pd.DataFrame(rows); luck = {}
    for i, M in MK.items():
        for nm in SETUPS: x = keep[(i, nm)]; r, c = random_entries(M, x, nm); luck[(i, nm, 'random')] = r; print(i, nm, 'random entries:', round(r.mean(), 1), 'avg per trade,', round(c), 'trades a round, share at least as good as hers', round((r >= x.usd.mean()).mean(), 4), flush=True)
    print(t.round(3).to_string(index=False)); t.to_csv('results/main.csv', index=False); pickle.dump((keep, luck), open('data/main.pkl', 'wb'))
