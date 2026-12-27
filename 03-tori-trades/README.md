# 03 · Tori Trades trendlines

4-hour chart, trendlines only. She posted $302,000 from 14 trades in 2025. Her three setups are written down here as fixed rules, coded, and tested on 13½ years of Nasdaq and S&P 500 futures.

Development data only: NQ/ES 1-minute bars, Databento GLBX.MDP3, 7 Jun 2010 to 15 Dec 2023. The holdout (from 16 Dec 2023) is never loaded. Holdout looks to date: 0.

## Run it
    SB_DATA=/folder/with/minute/files ./run_all.sh
Python 3 with pandas, numpy and pyarrow, plus gcc. File 01 builds the minute files (`nq_front_dev.parquet`, `nq_dev_outrights.csv` and the same two for ES).

## The rules
RULES.md comes from her own posts and videos plus the playbook in her name on TradeZella. It was written and hashed before any result (RULES.sha256). RULES_FIX.md is one correction to the bounce stop, made before any profit or loss was looked at.

- 4-hour bars from the 18:00 New York open. A swing beats three bars on each side and only exists once those bars have closed.
- A line runs through two swings. A touch is a swing within 0.2 ATR of it. No bar may close through the line, and no wick may poke more than 0.2 ATR past it.
- Three setups: 3-touch break (the main test), 2-touch break, bounce. At least a week from the first touch to the entry.
- The stop sits 0.25 ATR behind the safety line, the closest valid line on the other side, and trails with it. No target. No safety line, no trade.
- $1,000 risk per trade. Costs: $5 per NQ/ES round trip, $1.50 per micro, 1 tick on market orders, 2 ticks on stops, and a full extra round trip for a contract roll.

## Pipeline
1. scripts/prep.py: back-adjusts the front contract at every roll and builds 4-hour, 1-hour and daily bars
2. scripts/lines.c, core.py: draws the lines, finds breaks and bounces, trades them on 1-minute bars
3. scripts/check_engine.py: a second engine in plain Python, compared trade by trade
4. scripts/main.py: the three setups, 2,000 rounds of random entries, 200 reshuffled charts
5. scripts/recount.py: every dollar counted again from the second engine's trades
6. scripts/her_year.py: how often these rules produce a year like hers
7. scripts/grid.py: 1,458 versions on both markets
8. scripts/rest.py: years, long and short, 1-hour and daily bars, the $100K challenge
9. scripts/extra.py: added after the plan. The 1,458 versions on reshuffled charts, and charts with a real trend planted in them

## Headline results (results/)
| Setup | Market | Trades | Winners | Average trade, 95% range | Random entries at least as good | Reshuffled charts at least as good |
| --- | --- | --- | --- | --- | --- | --- |
| 3-touch break (main test) | NQ | 208 | 30% | −$115 (−$240 to +$24) | 65% | 86% |
| 3-touch break | ES | 219 | 24% | −$181 (−$303 to −$46) | 72% | 95% |
| 2-touch break | NQ | 380 | 34% | −$62 (−$163 to +$44) | 51% | 82% |
| 2-touch break | ES | 384 | 30% | −$144 (−$243 to −$36) | 60% | 93% |
| Bounce | NQ | 1,853 | 21% | −$84 (−$146 to −$19) | 99.9% | 89% |
| Bounce | ES | 1,759 | 21% | −$64 (−$133 to +$8) | 51% | 49% |

RULES.md asks for four things before calling it an edge. The main test passes none of them: no edge.

- Without fees and slippage, five of the six still lose. The ES bounce makes $14 a trade.
- The real NQ chart had 659 broken lines with three or more touches. Charts made of the same bars in random order had 642 on average.
- 1,458 versions: 590 make money on NQ, 103 on ES, 60 on both. On reshuffled NQ charts, 587 make money on average.
- $100K challenge (+$10,000, then +$5,000, out at −$10,000 or −$5,000 in a day): 74 bought, 7 passed, 61 failed, 6 still open when the data ends.
- The code does find a trend when one is there: with one planted in reshuffled charts, the main setup makes $596 a trade.
- A year like hers comes up about 13 times in 100,000 when 13 trades are drawn at random from the NQ list. That says how rare such a year is for these rules. It says nothing about whether her numbers are true.

## What this does not show
She draws and rates lines by eye and skips trades. This is the written version, not her. She mostly trades platinum and has traded crude oil, and neither is tested here.
