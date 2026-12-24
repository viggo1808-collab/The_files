"""The six locked cells: every setup with SMT vs the same setup without it. Trades on NQ, ES is the second opinion."""
import sys, json; sys.path.insert(0, 'scripts'); from core import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '01-ict-silver-bullet', 'scripts')); import engine as ep1

def silver_bullet(A, B, inst='NQ'):
    tr = ep1.run(A); by = {d['sess']: d for d in B}; ad = {d['sess']: d for d in A}; st = []
    def levels(x):   # the same six levels file 01 uses, by name
        i0 = np.searchsorted(x['m'], 570); iw = np.searchsorted(x['m'], 600); h, l = x['h'], x['l']; n = np.nan
        return dict(day_high=x['pdh'], day_low=x['pdl'], night_high=h[:i0].max() if i0 else n, night_low=l[:i0].min() if i0 else n, open_high=h[i0:iw].max() if iw > i0 else n, open_low=l[i0:iw].min() if iw > i0 else n)
    for r in tr.itertuples():
        d, a = by[r.sess], ad[r.sess]; la, lb = levels(a), levels(d); name = next(k for k in la if la[k] == r.swept_level)
        k = (d['m'] >= (600 if name.startswith('open') else 570)) & (d['m'] <= r.t_c3)   # since the open, or since the opening range is complete
        took = k.any() and (d['h'][k].max() > lb[name] if r.dir < 0 else d['l'][k].min() < lb[name])
        st.append(('AGREE' if took else 'SMT_N', name) if lb[name] == lb[name] else ('NA', name))
    tr['state'] = [x[0] for x in st]; tr['level'] = [x[1] for x in st]; tr = tr[tr.state != 'NA'].copy()
    tr['smt'] = tr.state == 'SMT_N'; tr['Rn'] = 0.; usd, pts = ep1.net(tr, inst); tr['usd'] = usd; tr['Rn'] = usd / (tr['risk'] * COST[inst]['pv']); tr['gross'] = tr['pts'] * COST[inst]['pv']
    idx = pd.DatetimeIndex([d['sess'] for d in A]); tr['s'] = idx.get_indexer(tr['sess']); tr['why'] = tr['why'].map({'stop': 0, 'target': 1, 'time': 2, 'eod': 2}); return tr

def compare(x, seed=1, nb=10000, yes=None, no=None):
    """x: filled trades with columns s, sess, smt, Rn. Returns uplift, day-bootstrap range, label-slide p."""
    rng = np.random.default_rng(seed); y = x['smt'].values if yes is None else yes; z = ~y if no is None else no
    R = x['Rn'].values; up = R[y].mean() - R[z].mean(); u, inv = np.unique(x['s'].values, return_inverse=True); D = len(u)
    s1, n1, s0, n0 = [np.bincount(inv, w, D) for w in (R*y, y*1., R*z, z*1.)]
    B = np.empty((nb, 3))
    for b in range(nb):
        w = np.bincount(rng.integers(0, D, D), minlength=D); a, c = (w@s1)/(w@n1), (w@s0)/(w@n0); B[b] = a - c, a, c
    yr = x['sess'].dt.year.values; keep = y | z; ys, Rs, yy = y[keep], R[keep], yr[keep]; blocks = [np.nonzero(yy == q)[0] for q in np.unique(yy)]; cnt = ys.sum(); T = Rs.sum(); N = len(Rs); null = np.zeros(nb)
    for bl in blocks:      # circular slide inside the year, all shifts at once by FFT
        n = len(bl); f = np.fft.rfft(ys[bl].astype(float), n); g = np.fft.rfft(Rs[bl], n); cc = np.fft.irfft(np.conj(f)*g, n); null += cc[rng.integers(0, n, nb)]
    null = null/cnt - (T - null)/(N - cnt); p = (1 + (np.abs(null - null.mean()) >= abs(up - null.mean()) - 1e-12).sum())/(nb+1)
    q = np.percentile(B, [2.5, 97.5], axis=0)
    return dict(uplift=up, lo=q[0,0], hi=q[1,0], p=p, smt_R=R[y].mean(), smt_lo=q[0,1], smt_hi=q[1,1], no_R=R[z].mean(), no_lo=q[0,2], no_hi=q[1,2], n_smt=int(y.sum()), n_no=int(z.sum()), win_smt=(x['usd'].values[y] > 0).mean(), win_no=(x['usd'].values[z] > 0).mean(), usd_smt=x['usd'].values[y].sum(), usd_no=x['usd'].values[z].sum(), avg_usd_smt=x['usd'].values[y].mean(), avg_usd_no=x['usd'].values[z].mean(), null_sd=null.std()), null

def holm(p):
    o = np.argsort(p); m = len(p); a = np.empty(m); r = 0
    for k, i in enumerate(o): r = max(r, (m-k)*p[i]); a[i] = min(1, r)
    return a
def cells(A, B, inst='NQ', seed=1):
    M = Market(A, B); rows, tr = [], {}
    for s in range(1, 6):
        x = filled(M.run(setup=s), inst); x = x[x.state != 0] if s == 1 else x; tr[NAMES[s]] = x
    tr['Silver Bullet'] = silver_bullet(A, B, inst); nul = {}
    for k, x in tr.items():
        r, nul[k] = compare(x, seed); r['setup'] = k; r2, _ = compare(x, seed, 4000, no=(x.state.isin([3, 'AGREE'])).values); r['uplift_vs_agree'], r['p_vs_agree'] = r2['uplift'], r2['p']; rows.append(r)
    t = pd.DataFrame(rows).set_index('setup'); t['holm'] = holm(t['p'].values); return t, tr, nul, M
if __name__ == '__main__':
    A, B = load(); t, tr, nul, M = cells(A, B); ref = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '01-ict-silver-bullet', 'results', 'out_base_trades.csv')); sb = ep1.run(pickle.load(open(f'{D}/days_dev.pkl','rb'))); print('file 01 trades reproduced:', len(sb), len(ref), abs(sb.pts.sum() - ref.pts.sum()) < 1e-6)
    pd.set_option('display.width', 250, 'display.max_columns', 40); print(t[['n_smt','n_no','win_smt','win_no','smt_R','no_R','uplift','lo','hi','p','holm','uplift_vs_agree','p_vs_agree']].round(4).to_string()); print(t[['smt_lo','smt_hi','no_lo','no_hi','usd_smt','usd_no','avg_usd_smt','avg_usd_no']].round(3).to_string())
    t.to_csv('results/main.csv'); pickle.dump(dict(trades=tr, null=nul, table=t), open('data/main.pkl', 'wb'))
