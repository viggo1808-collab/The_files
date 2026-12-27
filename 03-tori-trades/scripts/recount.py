"""Dollars again: the second engine's own trade list and plain arithmetic, one trade at a time. Compared with main.csv."""
import sys; sys.path.insert(0, 'scripts'); from core import *; from check_engine import engine
main = pd.read_csv('results/main.csv').set_index(['market', 'setup'])
for inst, point, mini, micro_point in (('nq', 20., 5., 2.), ('es', 50., 5., 5.)):
    M = Mkt(inst); M.raw = True; ends = M.b['en']; rolls = np.nonzero(M.b['roll'])[0]
    for nm in SETUPS:
        y = engine(M, nm); usd = []; won = 0
        for r in y.itertuples():
            risk = abs(r.entry - r.stop); micros = int(1000/(risk*micro_point) + 1e-9)
            if micros == 0: continue
            minis, rest = divmod(micros, 10); fee = minis*5. + rest*1.5
            slip = {1: 2, 3: 0}.get(r.why, 1)*.25                      # stop orders lose 2 ticks, market exits 1. the entry tick is already in the entry price
            got = r.side*(r.exit - r.entry) - slip
            first = int(np.searchsorted(ends, r.m0, 'right')); last = int(np.searchsorted(ends, r.m1, 'right')); nr = int(((rolls > first) & (rolls <= last)).sum())
            u = got*(minis*point + rest*micro_point) - fee - nr*(fee + .5*(minis*point + rest*micro_point)); usd.append(u); won += u > 0
        z = main.loc[(inst, nm)]; print(f"{inst} {nm}: recount {len(usd)} trades, avg {np.mean(usd):.2f}, total {sum(usd):.0f}, won {won/len(usd):.4f} | main {int(z.n)} trades, avg {z.avg:.2f}, total {z.total:.0f}, won {z.win:.4f}", flush=True)
