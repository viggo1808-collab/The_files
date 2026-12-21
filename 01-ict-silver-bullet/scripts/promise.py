import pickle, pandas as pd, numpy as np, sys, json
sys.path.insert(0, 'scripts'); from engine import run, stats, net, TICK
days = pickle.load(open('data/days_dev.pkl','rb')); idx = pd.Index([d['sess'] for d in days])
R = lambda s: {k:(round(float(v),3) if isinstance(v,(float,np.floating)) else v) for k,v in s.items()}
out = {}
base = run(days); assert len(base) == 2967
usd, pts = net(base)
out['gross_usd'] = float(base['pts'].sum()*20); out['net_usd'] = float(usd.sum()); out['costs_usd'] = out['gross_usd'] - out['net_usd']
out['fees_usd'] = 5.0*len(base); out['slip_usd'] = out['costs_usd'] - out['fees_usd']
out['median_risk_pts'] = float(base['risk'].median()); out['mean_risk_pts'] = float(base['risk'].mean())
w = (usd > 0).values; streak = mx = 0
for x in w:
    streak = 0 if x else streak + 1; mx = max(mx, streak)
out['max_losing_streak'] = int(mx)
daily = pd.Series(usd.values, index=base['sess']).groupby(level=0).sum().reindex(idx, fill_value=0.0)
eq = daily.cumsum(); peak = eq.cummax(); under = eq < peak
# longest underwater stretch in calendar days
best, start = (None, None, 0), None
for d, u in under.items():
    if u and start is None: start = d
    if not u and start is not None:
        if (d - start).days > best[2]: best = (start, d, (d - start).days)
        start = None
if start is not None and (idx[-1] - start).days > best[2]: best = (start, idx[-1], (idx[-1] - start).days)
out['longest_underwater'] = [str(best[0].date()), str(best[1].date()), best[2]]
out['peak_date'] = str(eq.idxmax().date()); out['peak_usd'] = float(eq.max())
out['worst_day_usd'] = float(daily.min()); out['worst_day'] = str(daily.idxmin().date())
yr = pd.Series(usd.values, index=base['sess']).groupby(lambda d: d.year).sum()
out['years'] = {int(k): round(float(v)) for k, v in yr.items()}; out['losing_years'] = int((yr < 0).sum()); out['n_years'] = int(len(yr))
out['trade_days_share'] = len(base) / len(idx)
# promise: 5 handles a day
for p in (5, 10):
    tr = run(days, fixed_pts=p)
    s = stats(tr, idx); out[f'target_{p}h'] = R(s)
    out[f'target_{p}h_gross_win'] = float((tr['why'] == 'target').mean())
# hindsight: on how many days does SOME 1-min FVG formed 10:00-11:00 get followed by a 5-handle move its way before 16:00 (no stop)?
hit = tot = 0
for d in days:
    m, h, l = d['m'], d['h'], d['l']
    iW, iE, iX = np.searchsorted(m, 600), np.searchsorted(m, 660), np.searchsorted(m, 960)
    if iE - iW < 10: continue
    tot += 1; ok = False
    for i in range(iW + 2, iE):
        if l[i-2] > h[i] and l[i+1:iX].size and l[i+1:iX].min() <= h[i] - 5: ok = True; break
        if h[i-2] < l[i] and h[i+1:iX].size and h[i+1:iX].max() >= l[i] + 5: ok = True; break
    hit += ok
out['hindsight_5h_days'] = hit; out['hindsight_total_days'] = tot; out['hindsight_share'] = hit / tot
out['promise_pace_usd'] = 5 * len(idx) * 20
print(json.dumps(out, indent=1)); json.dump(out, open('out_promise.json','w'), indent=1)
