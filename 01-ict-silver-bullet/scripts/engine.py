"""ICT Silver Bullet backtest engine (NQ front month, development data only).
Canonical rules (ICT Silver Bullet as publicly taught):
  window   : one hour in New York time (AM = 10:00-11:00), hard boundary, one trade per window
  liquidity: levels = prior-day RTH high/low, session high/low from 18:00 to T0 (=window-30m, i.e. overnight for AM),
             and the T0..window-start range high/low (active from window start). A bar 'sweeps' when it trades through
             a level not yet taken. Bias = side of the most recent sweep: buy-side swept -> look for shorts, sell-side -> longs.
  setup    : first fair value gap formed fully inside the window, after the sweep, against the swept side
             (bear FVG: low[c1] > high[c3] with bearish displacement candle c2; bull mirrored), gap >= min_gap ticks
  entry    : limit on the retest of the gap (edge = first touch, or 'ce' = midpoint); must fill before the window ends
  stop     : beyond the sweep extreme (extreme from the sweep bar to the end of the FVG) + 1 tick
  target   : 2R (fixed) or the nearest opposing liquidity if it is >= 2R away (else no trade)
  exit     : stop / target, else time exit at min(window+6h, 16:00) NY. Stop assumed first if both hit in one bar;
             no target fill counted on the entry bar.
"""
import numpy as np
TICK = 0.25

def resample(m, o, h, l, c, tf):
    if tf == 1: return m, o, h, l, c, np.arange(len(m)), np.arange(len(m))
    k = (m // tf) * tf
    starts = np.r_[0, np.nonzero(np.diff(k))[0] + 1]
    ends = np.r_[starts[1:], len(m)] - 1
    return (k[starts], o[starts], np.maximum.reduceat(h, starts), np.minimum.reduceat(l, starts), c[ends], starts, ends)

def run(days, W=600, tf=1, entry='edge', target='2R', R=2.0, need_sweep=True, min_gap=1, through=0, delay=0,
        stop_buf=1, exit_at=None, flip=False, require_displacement=True, fixed_pts=None):
    trades = []
    T0 = W - 30
    W_end = W + 60
    X = exit_at if exit_at is not None else min(W + 360, 960)
    for d in days:
        m, o, h, l, c = d['m'], d['o'], d['h'], d['l'], d['c']
        if m[0] > T0 or m[-1] < W_end: continue
        i0 = np.searchsorted(m, T0)
        if i0 == 0: continue
        sess_h, sess_l = h[:i0].max(), l[:i0].min()
        P0 = o[i0]
        lv = [sess_h, sess_l] + ([d['pdh'], d['pdl']] if not np.isnan(d['pdh']) else [])
        buy = sorted([x for x in lv if x > P0]); sell = sorted([x for x in lv if x < P0], reverse=True)
        iW = np.searchsorted(m, W); iE = np.searchsorted(m, W_end)  # bars [iW, iE) are inside the window
        if iW <= i0 or iE <= iW: continue
        orh, orl = h[i0:iW].max(), l[i0:iW].min()
        # sweep events on 1m bars from T0 to window end
        side = np.zeros(len(m), np.int8)  # +1 buy-side swept at bar j, -1 sell-side swept
        swl = np.full(len(m), np.nan)
        bl, sl = list(buy), list(sell)
        for j in range(i0, iE):
            if j == iW: bl.append(orh); sl.append(orl)
            hb = [x for x in bl if h[j] > x]; ls = [x for x in sl if l[j] < x]
            if hb: bl = [x for x in bl if x not in hb]
            if ls: sl = [x for x in sl if x not in ls]
            if hb and ls: side[j] = 9
            elif hb: side[j] = 1; swl[j] = max(hb)
            elif ls: side[j] = -1; swl[j] = min(ls)
        # FVGs on tf bars inside the window
        km, ko, kh, kl, kc, ks, ke = resample(m[iW:iE], o[iW:iE], h[iW:iE], l[iW:iE], c[iW:iE], tf)
        ks = ks + iW; ke = ke + iW
        taken = False
        for i in range(2, len(km)):
            if taken: break
            for dirn in (-1, 1):
                if dirn == -1:  # bearish FVG
                    if not (kl[i-2] > kh[i]): continue
                    if require_displacement and not (kc[i-1] < ko[i-1]): continue
                    lo_g, hi_g = kh[i], kl[i-2]
                else:
                    if not (kh[i-2] < kl[i]): continue
                    if require_displacement and not (kc[i-1] > ko[i-1]): continue
                    lo_g, hi_g = kh[i-2], kl[i]
                if hi_g - lo_g < min_gap * TICK - 1e-9: continue
                c1 = ks[i-2]; c3_end = ke[i]
                sw = None
                if need_sweep:
                    js = np.nonzero(side[i0:c1+1])[0]
                    if len(js) == 0: continue
                    j = i0 + js[-1]
                    if side[j] == 9: continue
                    want = 1 if dirn == -1 else -1   # bear FVG needs buy-side sweep
                    if side[j] != want: continue
                    sw = j
                else:
                    sw = c1
                d_eff = -dirn if flip else dirn
                if dirn == -1:
                    ext = h[sw:c3_end+1].max()
                    ent = lo_g if entry == 'edge' else round((lo_g + hi_g) / 2 / TICK) * TICK
                else:
                    ext = l[sw:c3_end+1].min()
                    ent = hi_g if entry == 'edge' else round((lo_g + hi_g) / 2 / TICK) * TICK
                stop = ext + stop_buf * TICK if dirn == -1 else ext - stop_buf * TICK
                risk = abs(stop - ent)
                if risk <= 0: continue
                if fixed_pts is not None:
                    tgt = ent - fixed_pts if dirn == -1 else ent + fixed_pts
                elif target == '2R':
                    tgt = ent - R * risk if dirn == -1 else ent + R * risk
                else:  # nearest opposing liquidity >= R*risk away
                    pool = [sess_h, sess_l, orh, orl, h[i0:c3_end+1].max(), l[i0:c3_end+1].min()] + ([d['pdh'], d['pdl']] if not np.isnan(d['pdh']) else [])
                    if dirn == -1:
                        cand = [x for x in pool if x < ent]
                        if not cand: continue
                        tgt = max(cand)
                        if ent - tgt < R * risk: continue
                    else:
                        cand = [x for x in pool if x > ent]
                        if not cand: continue
                        tgt = min(cand)
                        if tgt - ent < R * risk: continue
                if flip:  # placebo: same entry, mirrored trade (stop and target swap sides)
                    stop, tgt = ent + (ent - stop), ent + (ent - tgt)
                # fill on the retest, before the window closes
                k0 = c3_end + 1 + delay
                fill = None
                for k in range(k0, iE):
                    if dirn == -1 and h[k] >= ent + through * TICK: fill = k; break
                    if dirn == 1 and l[k] <= ent - through * TICK: fill = k; break
                taken = True  # first qualifying setup of the window is THE setup (one trade, then done)
                if fill is None: break
                xi = np.searchsorted(m, X)
                ex, why, xk = None, None, None
                for k in range(fill, len(m)):
                    if m[k] >= X:
                        ex, why, xk = o[k], 'time', k; break
                    up, dn = h[k], l[k]
                    if d_eff == 1:
                        if dn <= stop: ex, why, xk = stop, 'stop', k; break
                        if k > fill and up >= tgt: ex, why, xk = tgt, 'target', k; break
                    else:
                        if up >= stop: ex, why, xk = stop, 'stop', k; break
                        if k > fill and dn <= tgt: ex, why, xk = tgt, 'target', k; break
                if ex is None: ex, why, xk = c[-1], 'eod', len(m) - 1
                trades.append((d['sess'], d_eff, int(m[fill]), ent, stop, tgt, int(m[xk]), ex, why, risk, d_eff * (ex - ent), int(m[sw]), swl[sw], int(m[c1]), int(m[c3_end]), lo_g, hi_g))
                break
    import pandas as pd
    return pd.DataFrame(trades, columns=['sess','dir','t_in','entry','stop','target','t_out','exit','why','risk','pts','t_sweep','swept_level','t_c1','t_c3','gap_lo','gap_hi'])

COST = {'NQ': dict(pv=20.0, fee=5.0), 'MNQ': dict(pv=2.0, fee=1.5), 'ES': dict(pv=50.0, fee=5.0), 'MES': dict(pv=5.0, fee=1.5)}

def net(tr, inst='NQ', fee_mult=1.0, slip_stop=1, slip_time=1, slip_entry=0, slip_target=0):
    pv, fee = COST[inst]['pv'], COST[inst]['fee'] * fee_mult
    sl = np.where(tr['why'].eq('stop'), slip_stop, np.where(tr['why'].eq('target'), slip_target, slip_time)) + slip_entry
    pts_net = tr['pts'] - sl * TICK
    return pts_net * pv - fee, pts_net

def stats(tr, days_index, inst='NQ', **kw):
    import pandas as pd
    if len(tr) == 0: return dict(n=0)
    usd, pts = net(tr, inst, **kw)
    gross = tr['pts'] * COST[inst]['pv']
    daily = pd.Series(usd.values, index=tr['sess']).groupby(level=0).sum().reindex(days_index, fill_value=0.0)
    eq = daily.cumsum(); dd = (eq - eq.cummax()).min()
    win = (usd > 0).mean()
    pf = usd[usd > 0].sum() / -usd[usd < 0].sum() if (usd < 0).any() else np.inf
    sh = daily.mean() / daily.std() * np.sqrt(252) if daily.std() > 0 else 0
    rmult = pts / tr['risk']
    gp = gross[gross > 0].sum()
    return dict(n=len(tr), win=win, avgR=rmult.mean(), pf=pf, net=usd.sum(), avg=usd.mean(), sharpe=sh, maxdd=dd,
                t=usd.mean() / usd.std() * np.sqrt(len(usd)), avg_ticks=(pts / TICK).mean(),
                cost_share=(gross.sum() - usd.sum()) / gp if gp > 0 else np.nan, med_risk=tr['risk'].median())
