"""Build NQ front-month 1m bars, development period only (ts < 2023-12-16 UTC; holdout rows were never copied in).
Roll rule: for session date D, trade the contract that had the highest total volume in session D-1 (no look-ahead).
Session date: NY time + 6h (CME session 18:00 ET -> 17:00 ET)."""
import pandas as pd, numpy as np, sys
src, out = sys.argv[1], sys.argv[2]
df = pd.read_csv(src, dtype={'open':'float64','high':'float64','low':'float64','close':'float64','volume':'int64','symbol':'category'})
df['ts'] = pd.to_datetime(df['ts'], utc=True)
assert df['ts'].max() < pd.Timestamp('2023-12-16', tz='UTC')
ny = df['ts'].dt.tz_convert('America/New_York')
df['ny'] = ny.dt.tz_localize(None)
df['sess'] = (df['ny'] + pd.Timedelta(hours=6)).dt.normalize()
vol = df.groupby(['sess','symbol'], observed=True)['volume'].sum().reset_index()
lead = vol.sort_values(['sess','volume']).groupby('sess').tail(1).set_index('sess')['symbol'].astype(str)
sess = lead.index.sort_values()
front = lead.shift(1).reindex(sess)
front.iloc[0] = lead.iloc[0]
roll = pd.DataFrame({'sess':sess, 'front':front.values})
df['symbol'] = df['symbol'].astype(str)
m = df.merge(roll, on='sess')
m = m[m['symbol']==m['front']].drop(columns=['front'])
m = m.sort_values('ts').reset_index(drop=True)
print(len(m), m['ts'].min(), m['ts'].max(), m['symbol'].nunique(), 'contracts')
print(roll['front'].ne(roll['front'].shift()).sum(), 'rolls')
m[['ts','ny','sess','open','high','low','close','volume','symbol']].to_parquet(out)
roll.to_csv(out.replace('.parquet','_roll.csv'), index=False)
