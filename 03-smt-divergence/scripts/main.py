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
