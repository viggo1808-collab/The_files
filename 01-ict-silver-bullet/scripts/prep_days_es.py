"""Per-session arrays for the front contract + prior-day RTH high/low of the SAME contract (dev data only)."""
import pandas as pd, numpy as np, pickle
o = pd.read_csv('data/es_dev_outrights.csv', usecols=['ts','high','low','symbol'], dtype={'symbol':'category'})
o['ts'] = pd.to_datetime(o['ts'], utc=True)
ny = o['ts'].dt.tz_convert('America/New_York').dt.tz_localize(None)
mins = ny.dt.hour*60 + ny.dt.minute
rth = (mins >= 570) & (mins < 960) & (ny.dt.dayofweek < 5)
o = o[rth.values].copy(); o['d'] = ny[rth].dt.normalize().values
rthhl = o.groupby(['d','symbol'], observed=True).agg(h=('high','max'), l=('low','min')).reset_index()
rthhl['symbol'] = rthhl['symbol'].astype(str)
f = pd.read_parquet('data/es_front_dev.parquet')
f['m'] = ((f['ny'] - f['sess']).dt.total_seconds()//60).astype(int)  # minutes from midnight of session date (evening before is negative)
days = []
rth_dates = sorted(rthhl['d'].unique())
prev_of = {d: (rth_dates[i-1] if i else None) for i, d in enumerate(rth_dates)}
lut = {(r.d, r.symbol): (r.h, r.l) for r in rthhl.itertuples()}
for sess, g in f.groupby('sess', sort=True):
    if sess.dayofweek >= 5: continue
    m = g['m'].values
    if not ((m >= 570) & (m < 960)).any(): continue  # no RTH (holiday)
    sym = g['symbol'].iloc[-1]
    pdd = prev_of.get(sess)
    pdhl = lut.get((pdd, sym)) if pdd is not None else None
    days.append(dict(sess=sess, sym=sym, m=m, o=g['open'].values, h=g['high'].values, l=g['low'].values, c=g['close'].values,
                     pdh=pdhl[0] if pdhl else np.nan, pdl=pdhl[1] if pdhl else np.nan))
print(len(days), 'sessions', days[0]['sess'].date(), days[-1]['sess'].date(), sum(np.isnan(d['pdh']) for d in days), 'without PDH')
pickle.dump(days, open('data/es_days_dev.pkl','wb'))
