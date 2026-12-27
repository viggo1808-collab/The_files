"""Rest of the locked plan: years, long and short, her 14 trades, 1-hour and daily bars, the prop account."""
import sys; sys.path.insert(0, 'scripts'); from core import *; from main import every_bar
def challenge(s, p, i, T1=10000, T2=5000, DD=10000, DAY=5000):
    N = len(s)
    for ph, T in ((1, T1), (2, T2)):
        eq = 0.; day = -1; d0 = 0.; nd = 0
        while True:
            if i >= N: return 0, i, ph
            if s[i] != day: day, d0 = s[i], eq; nd += 1
            eq += p[i]; i += 1
            if eq <= -DD or eq - d0 <= -DAY: return -1, i, ph
            if eq >= T and nd >= 4: break
        while i < N and s[i] == day: i += 1
    return 1, i, 2
