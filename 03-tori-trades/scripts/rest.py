"""Rest of the locked plan: years, long and short, her 14 trades, 1-hour and daily bars, the prop account."""
import sys; sys.path.insert(0, 'scripts'); from core import *; from main import every_bar
def challenge(s, p, i, T1=10000, T2=5000, DD=10000, DAY=5000):
    N = len(s)
    for ph, T in ((1, T1), (2, T2)):
        eq = 0.; day = -1; d0 = 0.; nd = 0
        while True:
            if i >= N: return 0, i, ph
            if s[i] != day: day, d0 = s[i], eq; nd += 1
            eq += p[i]; i += 1
            if eq <= -DD or eq - d0 <= -DAY: return -1, i, ph
            if eq >= T and nd >= 4: break
        while i < N and s[i] == day: i += 1
    return 1, i, 2
def rates(s, p):
    first = np.r_[0, np.nonzero(np.diff(s))[0]+1]; q = [challenge(s, p, i) for i in first]; r = np.array([a for a, _, _ in q]); done = r != 0
    i = 0; b = w = l = 0; life = []
    while i < len(s):
        a, j, _ = challenge(s, p, i); b += 1; w += a == 1; l += a == -1
        if a: life.append(s[j-1]-s[i]+1)
        while j < len(s) and s[j] == s[j-1]: j += 1
        i = j
    return dict(pass_rate=(r[done] == 1).mean() if done.any() else np.nan, starts=int(done.sum()), unfinished=int((~done).sum()), bought=b, passed=w, blown=l, sessions=float(np.median(life)) if life else np.nan)
if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 40); keep, luck = pickle.load(open('data/main.pkl', 'rb')); MK = {i: Mkt(i) for i in ('nq', 'es')}
    for i, M in MK.items():
        for nm in SETUPS:
            x = keep[(i, nm)]; y = x.groupby('year').usd.agg(['size', 'mean', 'sum']).round(0)
            print(f'\n{i} {nm}: years up {(y["sum"] > 0).sum()} of {len(y)}; long {x.usd[x.side > 0].mean():.0f} ({(x.side > 0).sum()}), short {x.usd[x.side < 0].mean():.0f} ({(x.side < 0).sum()})'); print(y.T.to_string())
    print('\nHER 14 TRADES. Hers: 10 of 13 closed trades won (76.9%), +302K with an average loser of 16K = +18.9 average losers'); g = np.random.default_rng(3)
    for i in MK:
        for nm in list(SETUPS)[:2]:
            u = keep[(i, nm)].usd.values; al = -u[u <= 0].mean(); s = g.choice(u, (1000000, 14)); w = (s > 0).sum(1); t = s.sum(1)/al; c = np.array([((v > 0).sum(), v.sum()/al) for v in np.lib.stride_tricks.sliding_window_view(u, 14)])
            print(f'{i} {nm}: win {np.mean(u > 0):.3f}; 11+ winners of 14: {np.mean(w >= 11):.6f}; +18.9 losers: {np.mean(t >= 18.9):.6f}; both {np.mean((w >= 11) & (t >= 18.9)):.7f}; profitable 14s {np.mean(t > 0):.3f}; best real run of 14: {int(c[:, 0].max())} winners, {c[:, 1].max():.1f} losers')
    print('\nOTHER BARS'); R = []
    for i in MK:
        for tf in ('1h', '1d'):
            Z = Mkt(i, tf)
            for nm, kw in SETUPS.items(): x = Z.trades(**kw); R.append(dict(market=i, bars=tf, setup=nm, **stat(x)))
            print(i, tf, 'done', flush=True)
    R = pd.DataFrame(R).drop(columns='days'); print(R.round(2).to_string(index=False)); R.to_csv('results/other_bars.csv', index=False)
    print('\nPROP ACCOUNT, 100K, 1% risk'); P = []
    for i, M in MK.items():
        for nm in SETUPS:
            ss = np.unique(M.b['sess']); x = keep[(i, nm)]; r = rates(np.searchsorted(ss, x.sess.values), x.usd.values); f = every_bar(M, nm); f = f.sort_values('m0'); s, p, m0, m1 = np.searchsorted(ss, f.sess.values), f.usd.values, f.m0.values, f.m1.values; g = np.random.default_rng(5); q = []; pr = min(.9, len(x)/M.n*1.0)
            for _ in range(200):
                busy = -1; ks = []
                for k in np.nonzero(g.random(len(p)) < pr)[0]:
                    if m0[k] > busy: ks.append(k); busy = m1[k]
                z = rates(s[ks], p[ks]); q.append((z['pass_rate'], z['starts']))
            q = np.array(q); P.append(dict(market=i, setup=nm, **r, random_entry_pass=np.nansum(q[:, 0]*q[:, 1])/q[:, 1].sum()))
    P = pd.DataFrame(P); print(P.round(3).to_string(index=False)); P.to_csv('results/prop.csv', index=False)
