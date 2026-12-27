"""Her three setups on NQ and ES."""
import sys; sys.path.insert(0, 'scripts'); from core import *
if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 40); rows = []; keep = {}; MK = {i: Mkt(i) for i in ('nq', 'es')}
    for i, M in MK.items():
        for nm, kw in {**SETUPS, 'Bounce, first version': FIRST_BOUNCE}.items(): x = M.trades(**kw); keep[(i, nm)] = x; rows.append(dict(market=i, setup=nm, **stat(x)))
    t = pd.DataFrame(rows); print(t.round(3).to_string(index=False)); t.to_csv('results/main.csv', index=False)
