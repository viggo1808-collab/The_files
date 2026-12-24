"""Loads the development sessions and builds the paired NQ/ES bars."""
import numpy as np, pandas as pd, pickle, os
D = os.environ.get('SMT_DAYS', 'data')

def load():
    nq = {d['sess']: d for d in pickle.load(open(f'{D}/days_dev.pkl', 'rb'))}; es = {d['sess']: d for d in pickle.load(open(f'{D}/es_days_dev.pkl', 'rb'))}
    both = sorted(set(nq) & set(es)); assert max(both) < pd.Timestamp('2023-12-16')
    keep = [s for s in both if nq[s]['sym'][2:] == es[s]['sym'][2:]]
    print(f'{len(nq)} NQ sessions, {len(es)} ES, {len(both)} shared, {len(both)-len(keep)} dropped (different expiry month), {len(keep)} used', keep[0].date(), keep[-1].date())
    return [nq[s] for s in keep], [es[s] for s in keep]

def bars(d, tf):
    m = d['m']; k = np.floor_divide(m, tf) * tf; st = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; en = np.r_[st[1:], len(m)] - 1
    return k[st], d['o'][st], np.maximum.reduceat(d['h'], st), np.minimum.reduceat(d['l'], st), d['c'][en]
