"""1-minute front contract -> back-adjusted minutes grouped into 4-hour, 1-hour and daily bars. Development years only."""
import numpy as np, pandas as pd, pickle, os, sys
SRC = os.environ.get('SB_DATA', '../01-ict-silver-bullet/data')
def prep(inst):
    f = pd.read_parquet(f'{SRC}/{inst}_front_dev.parquet'); assert f.ts.max() < pd.Timestamp('2023-12-16', tz='UTC')
    f = f.sort_values('ts').reset_index(drop=True); f['symbol'] = f.symbol.astype(str)
    chg = np.nonzero(f.symbol.values[1:] != f.symbol.values[:-1])[0] + 1      # first minute of each new contract
    out = pd.read_csv(f'{SRC}/{inst}_dev_outrights.csv', usecols=['ts', 'close', 'symbol']); out['ts'] = pd.to_datetime(out.ts, utc=True)
    by = {s: g.set_index('ts').close for s, g in out[out.symbol.isin(f.symbol.unique())].groupby('symbol')}
    adj = np.zeros(len(f)); gaps = []
    for i in chg:
        a, b = f.symbol[i-1], f.symbol[i]; t = f.ts[i]; x = by[a][:t - pd.Timedelta(seconds=1)].tail(3000); y = by[b][:t - pd.Timedelta(seconds=1)].tail(3000); j = x.index.intersection(y.index)
        g = y[j[-1]] - x[j[-1]]; gaps.append((str(t), a, b, g, str(j[-1]))); adj[:i] += g   # both contracts in the same minute
    d = dict(o=f.open.values + adj, h=f.high.values + adj, l=f.low.values + adj, c=f.close.values + adj, raw=f.close.values, ny=f.ny.values, sess=f.sess.values, gaps=gaps)
    roll = np.zeros(len(f), bool); roll[chg] = True; hrs = (f.ny.dt.hour.values - 18) % 24; sess = f.sess.values.astype('datetime64[D]').astype(int)
    for tf, slot in (('4h', hrs//4), ('1h', hrs), ('1d', hrs*0)):
        key = sess*100 + slot; st = np.r_[0, np.nonzero(np.diff(key))[0] + 1]; en = np.r_[st[1:], len(f)]
        d[tf] = dict(st=st.astype(np.int32), en=en.astype(np.int32), O=d['o'][st], H=np.maximum.reduceat(d['h'], st), L=np.minimum.reduceat(d['l'], st), C=d['c'][en-1], slot=slot[st], sess=f.sess.values[st], t=f.ny.values[st], roll=np.add.reduceat(roll, st).astype(np.int32))
    pickle.dump(d, open(f'data/{inst}.pkl', 'wb')); b = d['4h']; print(inst, len(f), 'minutes', len(b['O']), '4h bars', len(d['1d']['O']), 'days', len(gaps), 'rolls', 'biggest gaps', sorted(gaps, key=lambda g: -abs(g[3]))[:3]); return d
if __name__ == '__main__': [prep(i) for i in ('nq', 'es')]
