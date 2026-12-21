"""Topstep 50K Trading Combine lens (rules checked Dec 2026: $3,000 target, $2,000 Maximum Loss Limit trailing on
end-of-day balance and locking at the $50,000 start, best day <= 50% of profit, max 50 micros).
Approximation: one trade per day, realized P&L only (intraday open-trade drawdown not modelled -> slightly optimistic).
Size: MNQ contracts = floor(risk_usd / (stop_pts * $2)), 1..50. Fees $1.50 per MNQ round turn (placeholder), 1 tick slip on stops/time exits.
Start the Combine on every trading day 2010-2023 (development data) and run forward until pass or fail."""
import pandas as pd, numpy as np, sys, json
sys.path.insert(0, 'scripts')
TICK=0.25
def day_pnl(tr, risk_usd):
    n = np.clip(np.floor(risk_usd / (tr['risk'] * 2.0)), 0, 50)
    slip = np.where(tr['why'].isin(['stop','time','eod']), 1, 0) * TICK
    usd = n * ((tr['pts'] - slip) * 2.0 - 1.5)
    s = pd.Series(usd.values, index=tr['sess']).groupby(level=0).sum()
    return s, (n == 0).mean()
def combine(seq, target=3000, mll=2000):
    bal, peak_eod, best, prof = 0.0, 0.0, 0.0, 0.0
    for i, x in enumerate(seq):
        bal += x
        floor = min(peak_eod - mll, 0.0) if peak_eod - mll < 0 else 0.0
        floor = max(-mll, min(peak_eod - mll, 0.0))
        if bal <= floor: return 'fail', i + 1
        peak_eod = max(peak_eod, bal); best = max(best, x)
        if bal >= target and best <= 0.5 * bal: return 'pass', i + 1
    return 'open', len(seq)
def lens(daily, label):
    vals = daily.values; rows = []
    for st in range(0, len(vals) - 1):
        r, k = combine(vals[st:])
        rows.append((r, k))
    df = pd.DataFrame(rows, columns=['res','days'])
    p = (df.res=='pass').mean(); f = (df.res=='fail').mean()
    return dict(label=label, pass_rate=round(p,3), fail_rate=round(f,3), open=round(1-p-f,3),
                med_days_pass=float(df[df.res=='pass'].days.median()) if p>0 else None,
                med_days_fail=float(df[df.res=='fail'].days.median()) if f>0 else None)
idx = None
import pickle
days = pickle.load(open('data/days_dev.pkl','rb')); idx = pd.Index([d['sess'] for d in days])
out = []
for name, f in [('canonical', 'out_base_trades.csv'), ('best_of_48', 'out_best_trades.csv')]:
    tr = pd.read_csv(f, parse_dates=['sess'])
    for risk in (200, 300, 400, 500):
        s, zero = day_pnl(tr, risk)
        d = s.reindex(idx, fill_value=0.0)
        d = d[d != 0]  # only days with a trade move the account
        o = lens(d, f'{name} risk ${risk}'); o['skipped_trades_too_wide'] = round(float(zero),3); out.append(o)
# coin-flip baseline: same trade count rhythm, 2R target, zero edge (win prob 1/3), same costs at $300 risk
rng = np.random.default_rng(7); res=[]
for _ in range(4000):
    x = np.where(rng.random(400) < 1/3, 2*300, -300) - 15.0 - 10.0  # ~10 MNQ fees + slip
    res.append(combine(x))
df = pd.DataFrame(res, columns=['res','days'])
out.append(dict(label='coin flip 2R risk $300', pass_rate=round((df.res=='pass').mean(),3), fail_rate=round((df.res=='fail').mean(),3),
                med_days_pass=float(df[df.res=='pass'].days.median()), med_days_fail=float(df[df.res=='fail'].days.median())))
print(pd.DataFrame(out).to_string(index=False)); json.dump(out, open('out_prop.json','w'), indent=1)
