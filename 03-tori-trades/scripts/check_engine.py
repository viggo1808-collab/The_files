"""Second engine, plain Python, from RULES.md. Redraws every line from scratch on every bar, then trades minute by minute. Compared trade by trade with the C engine."""
import sys; sys.path.insert(0, 'scripts'); from core import *
def lines(u, c, a, sw, t, k, tol=.2, gap=6, look=390):
    """every valid line known after bar t closed: (A, B, touches, u[A], slope)"""
    S = [p for p in sw if p + k <= t and p >= t + 1 - look]; out = []
    if len(S) < 2: return out
    S = np.array(S); lo = S[0]; J = np.arange(lo, t+1); uu, cc, aa = u[lo:t+1], c[lo:t+1], a[lo:t+1]
    i, j = np.triu_indices(len(S), 1); A, B = S[i], S[j]; ok = (B - A >= gap) & (u[A] > u[B]); A, B = A[ok], B[ok]
    if not len(A): return out
    s = (u[B] - u[A])/(B - A); V = u[A][:, None] + s[:, None]*(J[None] - A[:, None]); after = J[None] > A[:, None]; atB = J[None] == B[:, None]
    bad = after & ((cc[None] > V) | (~atB & (uu[None] > V + tol*aa[None]))); g = ~bad.any(1)
    for A_, B_, s_ in zip(A[g], B[g], s[g]):
        T = [A_]
        for p in S[S > A_]:
            if p == B_: T.append(p); continue
            if p - T[-1] < gap or (p < B_ and B_ - p < gap): continue
            if abs(u[p] - (u[A_] + s_*(p - A_))) <= tol*a[p]: T.append(p)
        out.append((A_, B_, T, u[A_], s_))
    return out
def engine(M, setup, k=3, week=30, buf=.25, maxd=3.):
    b, d = M.b, M.d; H, L, C, a, n = M.H, M.L, M.C, M.a, M.n; U = [H, -L]; CC = [C, -C]; sw = []
    for u in U: sw.append([p for p in range(k, n-k) if all(u[p] > u[p-j] and u[p] >= u[p+j] for j in range(1, k+1)) and not np.isnan(a[p])])
    used = [{}, {}]; prev = [[], []]; pos = None; T = []; last = -1; todo = None
    import bisect
    for t in range(14, n):
        # orders decided at the last close
        if todo and pos is None:
            side, V, sl, st, e = todo; m0 = b['st'][t]
            if m0 > last:
                en = d['o'][m0]*side + .25
                if en > st and en - st <= maxd*a[t-1]: pos = dict(side=side, m=m0, en=en, st=st, r=en-st, V=V, sl=sl, t=e, hard=0, b0=t)
        todo = None; wait = []
        if pos is not None and pos.get('out'):
            m = b['st'][t]; T.append((pos['t'], pos['side'], pos['m'], pos['side']*pos['en'], pos['side']*(pos['en']-pos['r']), m, d['o'][m], 2)); last = m; pos = None
        # bounce: resting on lines known before this bar
        if setup == 'Bounce':
            cands = []
            for w in (0, 1):
                best = None
                for A, B, tc, u0, s in prev[w]:
                    v = u0 + s*(t - A)
                    if used[w].get((A, B)) or t - A < week or not (U[w][t] >= v and CC[w][t-1] < v): continue
                    if best is None or v < best[0]: best = (v, tc, s)
                if best:
                    for A, B, tc, _, _ in prev[w]:
                        if len(set(tc) & set(best[1])) >= 2: used[w][(A, B)] = True
                    cands.append((w, *best))
            free = pos is None
            for w, v, tc, s in sorted(cands, key=lambda q: -len(q[2])):
                side = 1 if w else -1; P = -v if w else v; h = a[t-1]
                m = next(m for m in range(b['st'][t], b['en'][t]) if (d['l'][m] <= P if side > 0 else d['h'][m] >= P))
                en = side*(min(d['o'][m], P) if side > 0 else max(d['o'][m], P)) + .25; new = dict(side=side, m=m, en=en, st=side*P - h, r=en - (side*P - h), V=side*P, sl=-s, t=t, hard=h, b0=t)
                if en <= side*P - h: continue
                if pos is None and m > last: pos = new
                elif pos is not None: wait.append(new)
        else: wait = []
        if pos is not None:
            sd = pos['side']
            for m in range(max(pos['m'], b['st'][t]), b['en'][t]):
                lo = d['l'][m] if sd > 0 else -d['h'][m]; op = sd*d['o'][m]
                if m > pos['m'] and op <= pos['st']: x = op
                elif lo <= pos['st']: x = pos['st']
                else: continue
                T.append((pos['t'], sd, pos['m'], sd*pos['en'], sd*(pos['en']-pos['r']), m, sd*x, 1)); last = m; pos = None; break
            if pos is None and wait:                      # a second bounce later in the same bar
                z = [q for q in wait if q['m'] > last]
                if z:
                    pos = z[0]; sd = pos['side']
                    for m in range(pos['m'], b['en'][t]):
                        lo = d['l'][m] if sd > 0 else -d['h'][m]; op = sd*d['o'][m]
                        if m > pos['m'] and op <= pos['st']: x = op
                        elif lo <= pos['st']: x = pos['st']
                        else: continue
                        T.append((pos['t'], sd, pos['m'], sd*pos['en'], sd*(pos['en']-pos['r']), m, sd*x, 1)); last = m; pos = None; break
        # the bar has closed: which lines broke, which are valid now
        now = [lines(U[w], CC[w], a, sw[w][bisect.bisect_left(sw[w], t-400):bisect.bisect_right(sw[w], t)], t, k) for w in (0, 1)]; sig = None
        if setup != 'Bounce':
            for w in (0, 1):
                br = [q for q in prev[w] if CC[w][t] > q[3] + q[4]*(t - q[0]) and not used[w].get((q[0], q[1])) and t + 1 - q[0] >= week and (len(q[2]) >= 3 if setup == '3-touch break' else len(q[2]) == 2)]
                for q in br:
                    for r in now[w]:
                        if len(set(q[2]) & set(r[2])) >= 2: used[w][(r[0], r[1])] = True
                if br:
                    q = sorted(br, key=lambda q: (-len(q[2]), q[0]))[0]; sig = (q, w) if sig is None or len(q[2]) > len(sig[0][2]) else sig
        near = []
        for w in (0, 1):
            v = [(q[3] + q[4]*(t + 1 - q[0]), q[4]) for q in now[w]]; v = [z for z in v if z[0] > CC[w][t]]; near.append(min(v) if v else None)
        if pos is not None:
            sd = pos['side']; cl = sd*C[t]
            if pos['hard']:
                if cl < pos['V']: pos['out'] = True
                pos['V'] += pos['sl']; q = near[1 if sd > 0 else 0]
                if q is not None and pos['V'] < -q[0] < cl: pos['V'], pos['sl'] = -q[0], -q[1]
                pos['st'] = max(pos['st'], pos['V'] - pos['hard'])
            else:
                pos['V'] += pos['sl']; q = near[1 if sd > 0 else 0]; c_ = [pos['V']] if pos['V'] < cl else []
                if q is not None and -q[0] > pos['V']: pos['V'], pos['sl'] = -q[0], -q[1]
                if q is not None: c_.append(-q[0])
                if c_: pos['st'] = max(pos['st'], max(c_) - buf*a[t])
        if sig and pos is None:
            w = sig[1]; side = -1 if w else 1; q = near[1 if side > 0 else 0]
            if q is not None: todo = (side, -q[0], -q[1], -q[0] - buf*a[t], t)
        prev = now
    return pd.DataFrame(T, columns=['t', 'side', 'm0', 'entry', 'stop', 'm1', 'exit', 'why'])
if __name__ == '__main__':
    for inst in ('nq', 'es'):
        M = Mkt(inst); M.raw = True
        for nm, kw in SETUPS.items():
            y = engine(M, nm); x = M.trades(**kw); x = x[x.why != 4]; j = x.merge(y, on=['t', 'side', 'm0'], suffixes=('', '_2'), how='outer', indicator=True); b = j[j._merge == 'both']
            same = (np.abs(b.entry - b.entry_2) < 1e-6) & (np.abs(b.stop - b.stop_2) < 1e-6) & (b.m1 == b.m1_2) & (np.abs(b.exit - b.exit_2) < 1e-6)
            print(f"{inst} {nm}: C engine {len(x)}, Python engine {len(y)}, matched {len(b)}, identical {int(same.sum())}, only C {(j._merge == 'left_only').sum()}, only Python {(j._merge == 'right_only').sum()}", flush=True)
