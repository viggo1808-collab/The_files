"""How rare is a year like hers for these rules? Draws trades at random from our own list.
Her post: $302K, 14 trades, 76.9% winners, average winner $35K, average loser $16K. 76.9% is 10 of 13, and 302/16 = 18.9 average losers of profit."""
import sys; sys.path.insert(0, 'scripts'); from core import *
def rare(u, n, wins, g, rounds=4_000_000, need=302/16):
    """out of 100,000 years: n trades with at least this many winners and this much profit, counted in average losers"""
    al = -u[u <= 0].mean(); hit = 0
    for _ in range(rounds//200_000): s = g.choice(u, (200_000, n)); hit += int((((s > 0).sum(1) >= wins) & (s.sum(1)/al >= need)).sum())
    return hit/rounds*1e5
if __name__ == '__main__':
    g = np.random.default_rng(14)
    for i in ('nq', 'es'):
        u = Mkt(i).trades(**SETUPS['3-touch break']).usd.values
        print(f'{i}, years out of 100,000 that look like hers: 13 trades with 10+ winners {rare(u, 13, 10, g):.1f}; 14 trades with 11+ winners {rare(u, 14, 11, g):.1f}')
