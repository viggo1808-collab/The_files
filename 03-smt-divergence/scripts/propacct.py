"""Every trade on a $100K prop account at 1% risk. Rules: RULES_PROP.md"""
import sys, json; sys.path.insert(0, 'scripts'); from main import *
RISK = 1000.
def prop_usd(d, inst='NQ'):
    """net dollars at 1% risk, contracts"""
    mic = COST['MNQ' if inst == 'NQ' else 'MES']; big = COST[inst]; n = np.floor(RISK/(d['risk'].values*mic['pv']) + 1e-9); nb = n//10; ns = n % 10; mk = d['mkt'].astype(int).values if 'mkt' in d else 0
    ticks = np.where(d['why'].values == 1, 0, 1) + mk; return (d['pts'].values - ticks*TICK)*mic['pv']*n - nb*big['fee'] - ns*mic['fee'], n
def account(x):
    x = x.copy(); x['p'], x['n'] = prop_usd(x); x = x[x.n > 0]; return one_at_a_time(x)
def challenge(s, p, i, T1=10000, T2=5000, DD=10000, DAY=5000):
    """from trade i on: (result, index after the last trade used, phase reached). result 1 pass, -1 fail, 0 unfinished"""
    N = len(s)
    for ph, T in ((1, T1), (2, T2)):
        eq = 0.; day = -1; d0 = 0.; nd = 0
        while True:
            if i >= N: return 0, i, ph
            if s[i] != day: day, d0 = s[i], eq; nd += 1
            eq += p[i]; i += 1
            if eq <= -DD or eq - d0 <= -DAY: return -1, i, ph
            if eq >= T and nd >= 4: break
        while i < N and s[i] == day: i += 1   # next phase starts the next session
    return 1, i, 2
def rates(o):
    s, p = o.s.values, o.p.values; first = np.r_[0, np.nonzero(np.diff(s))[0]+1]; r = np.array([challenge(s, p, i)[0] for i in first]); q = [challenge(s, p, i) for i in first]
    done = r != 0; ph1 = np.mean([(a == 1 or b == 2 and a == -1) for (a, _, b), d in zip(q, done) if d]) if done.any() else np.nan
    i = 0; b = w = l = 0; life = []
    while i < len(s):
        a, j, _ = challenge(s, p, i); b += 1; w += a == 1; l += a == -1; life.append(s[j-1]-s[i]+1 if a else np.nan)
        while j < len(s) and s[j] == s[j-1]: j += 1
        i = j
    return dict(pass_rate=(r[done] == 1).mean() if done.any() else np.nan, phase1=ph1, attempts=int(done.sum()), unfinished=int((~done).sum()), bought=b, passed=w, blown=l, median_days=float(np.nanmedian(life)) if len(life) else np.nan)
def coin(o, seed=1, runs=20000):
    rng = np.random.default_rng(seed); cnt = o.groupby('s').size().values; w = 0; ph1 = 0
    for _ in range(runs):
        ok = True
        for k, T in enumerate((10000, 5000)):
            eq = 0.; nd = 0
            while True:
                m = cnt[rng.integers(len(cnt))]; d0 = eq; nd += 1; dead = False; hit = False
                for u in rng.random(m):
                    eq += 2000 if u < 1/3 else -1000
                    if eq <= -10000 or eq-d0 <= -5000: dead = True; break
                    if eq >= T and nd >= 4: hit = True; break
                if dead or hit: break
            if dead: ok = False; break
            if k == 0: ph1 += 1
        w += ok
    return w/runs, ph1/runs
def summary(o, nd): y = o.groupby(o.sess.dt.year).p.sum(); d = o.groupby('s').p.sum().reindex(range(nd), fill_value=0); return dict(n=len(o), avg=o.p.mean(), total=o.p.sum(), win=(o.p > 0).mean(), years_up=int((y > 0).sum()), sharpe=d.mean()/d.std()*252**.5)
if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 40); A, B = load(); nd = len(A); tr = pickle.load(open('data/main.pkl', 'rb'))['trades']; rows = []; keep = {}
    for k, x in tr.items():
        x = x.copy(); x['mkt'] = x['mkt'] if 'mkt' in x else False; x['p'], x['n'] = prop_usd(x); z = x[x.n > 0]
        a, b = z.p[z.smt].mean(), z.p[~z.smt].mean()
        for nm, g in (('SMT', x[x.smt]), ('no SMT', x[~x.smt])):
            o = account(g); keep[(k, nm)] = o; r = dict(setup=k, which=nm, avg_every=a if nm == 'SMT' else b, **summary(o, nd), **rates(o)); 
            if nm == 'SMT': r['coin'], r['coin1'] = coin(o, runs=6000)
            r['size'] = o.n.median(); rows.append(r)
    t = pd.DataFrame(rows); print(t.round(3).to_string(index=False)); t.to_csv('results/prop.csv', index=False); pickle.dump(keep, open('data/prop.pkl', 'wb'))
