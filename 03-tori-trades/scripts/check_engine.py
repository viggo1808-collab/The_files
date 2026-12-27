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
