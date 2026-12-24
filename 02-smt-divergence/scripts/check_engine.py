"""Second implementation in plain Python, written from RULES.md, compared trade by trade with the C engine. Plus a look-ahead test."""
import sys; sys.path.insert(0, 'scripts'); from core import *
rng = np.random.default_rng(7); A, B = load(); pick = sorted(rng.choice(len(A), 150, replace=False)); A = [A[i] for i in pick]; B = [B[i] for i in pick]

def day(a, b, side, setup):
    sg = 1 if side < 0 else -1   # shorts on real prices, longs on mirrored prices
    def five(d):
        r = {}
        for m, o, h, l, c in zip(d['m'], d['o'], d['h'], d['l'], d['c']):
            k = m // 5 * 5; o, c = sg*o, sg*c; h, l = (h, l) if sg > 0 else (-l, -h)
            if k not in r: r[k] = [o, h, l, c]
            else: r[k][1] = max(r[k][1], h); r[k][2] = min(r[k][2], l); r[k][3] = c
        return r
    fa, fb = five(a), five(b); ks = sorted(set(fa) & set(fb)); X = [fa[k] for k in ks]; Y = [fb[k] for k in ks]; n = len(ks)
    O, H, L, Cc = zip(*X); EH = [y[1] for y in Y]
    sh = lambda h: [i for i in range(3, n-3) if all(h[i] > h[i-k] for k in (1,2,3)) and all(h[i] >= h[i+k] for k in (1,2,3))]
    ph, pe = sh(H), sh(EH); pl = sh([-x for x in L]); pairs = []
    for i in ph:
        c = [j for j in pe if abs(i-j) <= 2]
        if c: pairs.append((i, min(c, key=lambda j: (abs(i-j), j))))
    def smt(t):
        for i, j in reversed(pairs):
            s = max(i, j) + 4
            if s > t: continue
            if t - i > 48: return 'NONE', None
            wn = H[s:t+1]; we = EH[s:t+1]; n1, e1 = max(wn) > H[i], max(we) > EH[j]
            if not n1 and not e1: continue
            x = s + (wn.index(max(wn)) if n1 else we.index(max(we)))
            if t - x > 12: return 'NONE', None
            return ('AGREE' if n1 and e1 else 'SMT_N' if n1 else 'SMT_E'), x
        return 'NONE', None
    out = []
    for t in range(14, n):
        sig = ks[t] + 5
        if not 510 <= sig <= 660: continue
        last = H[t-11:t+1]; top = max(last); b0 = t-11 + last.index(top); st, x = smt(t); ent = None; start = None
        if setup == 1:
            if st != 'NONE' and x + 3 == t: ent = 'mkt'; start = x
        if setup == 2:
            if t-2 >= b0 and L[t-2] > H[t] and Cc[t-1] < O[t-1]: ent = H[t]; start = t-2
        if setup == 3 and b0 < t:
            g = [H[k] for k in range(max(0, t-14), t-2) if k+1 <= b0 and H[k] < L[k+2] and Cc[k+1] > O[k+1] and Cc[t] < H[k] and all(Cc[u] >= H[k] for u in range(k+2, t))]
            if g: ent = min(g); start = t-1
        if setup == 4 and b0 < t:
            lows = [p for p in pl if p < b0 and p+3 <= t and t-p <= 48]
            if lows and Cc[t] < L[lows[-1]] and all(Cc[u] >= L[lows[-1]] for u in range(b0, t)):
                q = next((q for q in range(b0, max(-1, b0-6), -1) if Cc[q] > O[q]), None)
                if q is not None and O[q] > Cc[t]: ent = O[q]; start = t-1
        if setup == 5 and b0 < t:
            olds = [i for i in ph if i+4 <= b0 and t-i <= 48]
            if olds and top > H[olds[-1]] and max(H[olds[-1]+4:t+1]) <= top:
                i = olds[-1]; seg = L[i+1:b0+1]; low = i+1 + seg.index(min(seg)); q = next((q for q in range(low, i-1, -1) if Cc[q] < O[q]), None)
                if q is not None and Cc[t] < L[q] and all(Cc[u] >= L[q] for u in range(b0, t)): ent = Cc[q]; start = t-1
        if ent is None: continue
        if st != 'NONE' and start < x: st = 'OFFLEG'
        stop = top + .25; pos = None; res = None
        for m, o, h, l, c in zip(a['m'], a['o'], a['h'], a['l'], a['c']):
            if m < sig: continue
            o, c = sg*o, sg*c; h, l = (h, l) if sg > 0 else (-l, -h)
            if pos is None:
                if m >= min(sig+60, 660): break
                if ent == 'mkt': ent = o
                if ent >= stop: break
                if h < ent: continue
                pos = m; tgt = ent - 2*(stop-ent)
            if m >= 960: res = ('time', m, o); break
            if h >= stop: res = ('stop', m, stop); break
            if m > pos and l <= tgt: res = ('target', m, tgt); break
            res = ('time', m, c)
        if pos is None:
            if ent == 'mkt' or ent >= stop: continue
            out.append((sig, st, round(sg*ent, 2), None, None, None, None))
        else: out.append((sig, st, round(sg*ent, 2), pos, res[0], res[1], round(sg*res[2], 4)))
    return out
M = Market(A, B); bad = tot = fl = 0
for setup in range(1, 6):
    d = M.run(setup=setup); ref = {}
    for s in range(len(A)):
        for side in (-1, 1): ref[(s, side)] = day(A[s], B[s], side, setup)
    got = {k: [] for k in ref}
    for r in d.itertuples():
        if setup == 1 and r.why < 0: continue
        got[(r.s, r.dir)].append((r.sig, STATE[r.state], round(r.entry, 2), None, None, None, None) if r.why < 0 else (r.sig, STATE[r.state], round(r.entry, 2), r.t_in, ['stop','target','time'][r.why], r.t_out, round(r.exit, 4)))
    n = sum(map(len, ref.values())); mis = [(k, set(ref[k]) ^ set(got[k])) for k in ref if ref[k] != got[k]]; tot += n; bad += len(mis); fl += int((d.why >= 0).sum())
    print(NAMES[setup], n, 'setups by hand,', len(d), 'by engine, sessions that differ:', len(mis), mis[:2])
print('TOTAL', tot, 'setups', fl, 'trades, mismatches', bad)
# look-ahead: scramble everything after 10:00 on every day; setups completed by 10:00 must not change
import copy; A2, B2 = copy.deepcopy(A), copy.deepcopy(B)
for d in A2 + B2:
    k = d['m'] >= 600; f = 1 + rng.normal(0, .002, k.sum())
    for c in 'ohlc': d[c] = d[c].astype(float).copy(); d[c][k] = np.round(d[c][k]*f*4)/4
    d['h'][k] = np.maximum.reduce([d[c][k] for c in 'ohlc']); d['l'][k] = np.minimum.reduce([d[c][k] for c in 'ohlc'])
M2 = Market(A2, B2); c = ['s','dir','sig','state','key','stop','entry']
for setup in range(1, 6):
    x, y = [m.run(setup=setup) for m in (M, M2)]; cc = c[:-1] if setup == 1 else c; x, y = [z[z.sig <= (595 if setup == 1 else 600)][cc].reset_index(drop=True) for z in (x, y)]
    print('look-ahead', NAMES[setup], len(x), 'same' if x.equals(y) else 'DIFFERENT')
