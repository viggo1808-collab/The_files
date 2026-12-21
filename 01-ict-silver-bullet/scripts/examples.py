import pickle, pandas as pd, numpy as np, sys
sys.path.insert(0, 'scripts'); from engine import run, stats
days = pickle.load(open('data/days_dev.pkl','rb')); idx = pd.Index([d['sess'] for d in days])
tr = run(days); print(stats(tr, idx)['net'], len(tr))
tr.to_csv('out_base_trades.csv', index=False)
c = tr[(tr.why=='target') & (tr.sess.dt.year==2023) & (tr.t_in < 640) & (tr.t_out-tr.t_in < 45) & (tr.t_sweep >= 570)].copy()
c['gap'] = c.gap_hi - c.gap_lo
print(c[['sess','dir','t_sweep','swept_level','t_c1','t_c3','gap_lo','gap_hi','t_in','entry','stop','target','t_out','risk']].head(25).to_string())
# buy & hold 1 NQ (sum of same-contract session-to-session close changes)
o = pd.read_csv('data/nq_dev_outrights.csv', usecols=['ts','close','symbol'])
o['ts'] = pd.to_datetime(o['ts'], utc=True); ny = o['ts'].dt.tz_convert('America/New_York').dt.tz_localize(None)
o['sess'] = (ny + pd.Timedelta(hours=6)).dt.normalize()
last = o.groupby(['sess','symbol']).close.last().reset_index()
roll = pd.read_csv('data/nq_front_dev_roll.csv', parse_dates=['sess'])
sess = roll.sess.values; tot = 0.0; lut = {(r.sess, r.symbol): r.close for r in last.itertuples()}
for i in range(1, len(roll)):
    f = roll.front.iloc[i]; a = lut.get((roll.sess.iloc[i-1], f)); b = lut.get((roll.sess.iloc[i], f))
    if a is not None and b is not None: tot += b - a
print('buy&hold pts', tot, 'usd per NQ', tot*20)
