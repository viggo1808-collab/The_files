import pickle, pandas as pd, numpy as np, sys, json
from scipy import stats as ss
sys.path.insert(0, 'scripts'); from engine import run, stats, net
days = pickle.load(open('data/days_dev.pkl','rb'))
idx = pd.Index([d['sess'] for d in days])
B = dict(W=600, tf=5, entry='ce', target='2R', need_sweep=False)
R = lambda s: {k:(round(float(v),3) if isinstance(v,(float,np.floating)) else v) for k,v in s.items()}
res = {}
tr = run(days, **B); res['best'] = R(stats(tr, idx)); res['best_mnq'] = R(stats(tr, idx, 'MNQ'))
# deflated Sharpe (Bailey & Lopez de Prado) on daily returns, N = 48 variants
grid = pd.read_csv('out_grid.csv')
usd, _ = net(tr); daily = pd.Series(usd.values, index=tr['sess']).groupby(level=0).sum().reindex(idx, fill_value=0.0)
sr = daily.mean()/daily.std(); T = len(daily); sk = ss.skew(daily); ku = ss.kurtosis(daily, fisher=False)
srs = grid['sharpe'].values/np.sqrt(252); N = len(grid); g = 0.5772156649
emax = np.sqrt(srs.var(ddof=1))*((1-g)*ss.norm.ppf(1-1/N) + g*ss.norm.ppf(1-1/(N*np.e)))
dsr = ss.norm.cdf((sr-emax)*np.sqrt(T-1)/np.sqrt(1-sk*sr+(ku-1)/4*sr**2))
psr0 = ss.norm.cdf((sr-0)*np.sqrt(T-1)/np.sqrt(1-sk*sr+(ku-1)/4*sr**2))
res['deflated'] = dict(N=N, daily_sr=round(sr,4), expected_max_sr_daily=round(emax,4), DSR=round(dsr,3), PSR_vs_0=round(psr0,3), bonferroni_p=round(min(1, 2*(1-ss.norm.cdf(stats(tr, idx)['t']))*N),3))
# stress
res['cost_x2_slip'] = R(stats(tr, idx, fee_mult=2, slip_entry=1, slip_stop=2, slip_time=2, slip_target=1))
res['cost_x2_slip_mnq'] = R(stats(tr, idx, 'MNQ', fee_mult=2, slip_entry=1, slip_stop=2, slip_time=2, slip_target=1))
res['fill_through_1tick'] = R(stats(run(days, **B, through=1), idx))
res['delay_1bar'] = R(stats(run(days, **B, delay=1), idx))
fr = []
for k, vals in dict(R=[1.5, 1.75, 2.25, 2.5, 3.0], tf=[3, 4, 6, 10, 15], min_gap=[2, 4, 8], stop_buf=[0, 2, 4]).items():
    for v in vals:
        kw = dict(B); kw[k] = v
        s = stats(run(days, **kw), idx); fr.append(dict(param=k, value=v, n=s['n'], sharpe=round(s['sharpe'],3), avgR=round(s['avgR'],3), net=s['net']))
for sh in (-10, -5, 5, 10):  # window shift in minutes
    kw = dict(B); kw['W'] = 600 + sh
    s = stats(run(days, **kw), idx); fr.append(dict(param='window_shift_min', value=sh, n=s['n'], sharpe=round(s['sharpe'],3), avgR=round(s['avgR'],3), net=s['net']))
fr = pd.DataFrame(fr); print(fr.to_string(index=False)); fr.to_csv('out_best_fragility.csv', index=False)
hrs = []
for W in range(60, 960, 60):
    kw = dict(B); kw['W'] = W; s = stats(run(days, **kw), idx)
    hrs.append(dict(hour=f'{W//60:02d}-{W//60+1:02d}', n=s['n'], sharpe=round(s['sharpe'],3), avgR=round(s['avgR'],3), net=s['net'], t=round(s['t'],2)))
hrs = pd.DataFrame(hrs); print(hrs.to_string(index=False)); hrs.to_csv('out_best_hours.csv', index=False)
usd, pts = net(tr); tr['usd'] = usd.values; tr['Rnet'] = pts/tr['risk']
res['long'] = R(stats(tr[tr.dir==1], idx)); res['short'] = R(stats(tr[tr.dir==-1], idx))
yr = tr.groupby(tr['sess'].dt.year).agg(n=('usd','size'), net=('usd','sum'), avgR=('Rnet','mean'), win=('usd', lambda x:(x>0).mean()))
print(yr.round(3).to_string()); yr.to_csv('out_best_years.csv')
# concentration
s_sorted = tr['usd'].sort_values(ascending=False)
k = int(np.ceil(0.05*len(tr)))
res['drop_top5pct_net'] = float(s_sorted.iloc[k:].sum())
mon = tr.groupby(tr['sess'].dt.to_period('M'))['usd'].sum()
res['drop_best_month_net'] = float(tr['usd'].sum() - mon.max()); res['best_month'] = str(mon.idxmax()); res['best_month_usd'] = float(mon.max())
# named stress periods
per = {'Aug 2011':('2011-08-01','2011-08-31'),'Aug15-Feb16':('2015-08-01','2016-02-29'),'Q4 2018':('2018-10-01','2018-12-31'),'Feb-Apr 2020':('2020-02-01','2020-04-30'),'2022 bear':('2022-01-01','2022-12-31')}
res['periods'] = {k:float(tr[(tr.sess>=a)&(tr.sess<=b)]['usd'].sum()) for k,(a,b) in per.items()}
res['why'] = tr['why'].value_counts().to_dict()
res['hold_median_min'] = float((tr['t_out']-tr['t_in']).median())
tr.to_csv('out_best_trades.csv', index=False)
print(json.dumps(res, indent=1, default=str)); json.dump(res, open('out_best_summary.json','w'), indent=1, default=str)
