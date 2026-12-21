import pickle, pandas as pd, numpy as np, sys, json, itertools
sys.path.insert(0, 'scripts'); from engine import run, stats, net
days = pickle.load(open('data/days_dev.pkl','rb'))
idx = pd.Index([d['sess'] for d in days])
R = lambda s: {k:(round(float(v),3) if isinstance(v,(float,np.floating)) else v) for k,v in s.items()}
out = {}
# A. variant grid
rows = []
for W, tf, ent, tgt, sw in itertools.product([180, 600, 840], [1, 5], ['edge','ce'], ['2R','liq'], [True, False]):
    tr = run(days, W=W, tf=tf, entry=ent, target=tgt, need_sweep=sw)
    s = stats(tr, idx, 'NQ'); sm = stats(tr, idx, 'MNQ')
    rows.append(dict(window={180:'03-04',600:'10-11',840:'14-15'}[W], tf=tf, entry=ent, target=tgt, sweep=sw,
                     n=s['n'], win=s['win'], avgR=s['avgR'], pf=s['pf'], net_nq=s['net'], sharpe=s['sharpe'], t=s['t'],
                     maxdd=s['maxdd'], net_mnq=sm['net'], sharpe_mnq=sm['sharpe'], avg_ticks=s['avg_ticks']))
grid = pd.DataFrame(rows); grid.to_csv('out_grid.csv', index=False)
pd.set_option('display.width', 250)
print(grid.round(3).sort_values('sharpe', ascending=False).to_string(index=False))
# B. hour placebo (canonical rules at every hour)
hrs = []
for W in range(60, 960, 60):
    tr = run(days, W=W)
    s = stats(tr, idx, 'NQ')
    hrs.append(dict(hour=f'{W//60:02d}-{W//60+1:02d}', n=s['n'], win=s['win'], avgR=s['avgR'], sharpe=s['sharpe'], net=s['net'], t=s['t']))
hrs = pd.DataFrame(hrs); hrs.to_csv('out_hours.csv', index=False); print(hrs.round(3).to_string(index=False))
# C. flip placebo + D per year on canonical
base = run(days); flip = run(days, flip=True)
out['base'] = R(stats(base, idx, 'NQ')); out['base_mnq'] = R(stats(base, idx, 'MNQ')); out['flip'] = R(stats(flip, idx, 'NQ'))
gross = base.assign(R=base['pts']/base['risk'])
out['base_gross_avgR'] = float(gross['R'].mean()); out['flip_gross_avgR'] = float((flip['pts']/flip['risk']).mean())
usd, _ = net(base, 'NQ'); base['usd'] = usd.values
yr = base.groupby(base['sess'].dt.year).agg(n=('usd','size'), net=('usd','sum'), win=('usd', lambda x: (x>0).mean()), avgR=('pts', 'sum'))
yr['avgR'] = base.groupby(base['sess'].dt.year).apply(lambda g: (g['pts']/g['risk']).mean())
print(yr.round(3).to_string()); yr.to_csv('out_years.csv')
base.to_csv('out_base_trades.csv', index=False)
print(json.dumps(out, indent=1, default=str))
json.dump(out, open('out_summary.json','w'), indent=1, default=str)
