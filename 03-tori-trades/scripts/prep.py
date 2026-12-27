"""1-minute front contract -> back-adjusted minutes Development years only."""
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
