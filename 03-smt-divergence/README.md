# 03 · SMT divergence

SMT divergence: the Nasdaq (NQ) and the S&P 500 (ES) disagree at a swing. One breaks its old high, the other one doesn't. It's taught as a confluence, so it's tested as one: the same setup with SMT against the same setup without it.

Development data only: NQ/ES 1-minute bars, Databento GLBX.MDP3, 7 Jun 2010 to 15 Dec 2023. The holdout (from 16 Dec 2023) is never loaded. Holdout looks to date: 0.

## Run it
    SMT_DAYS=/folder/with/session/files ./run_all.sh
Python 3 with pandas, numpy and scipy, plus gcc. File 01 builds the session files.

## The rules
RULES.md was written and hashed before any result (RULES.sha256). RULES_PROP.md holds the prop account rules, added after the main result and before the account test.

- 5-minute chart, 8:30 to 11:00 New York. Swing = beats three candles on each side, on both markets, within two candles of each other.
- Six setups: SMT alone, fair value gap, inversion fair value gap, order block retest, breaker retest, Silver Bullet (file 01).
- Stop 1 tick above the last hour's high, target 2R, flat at 16:00. If stop and target sit in the same minute, the stop counts first.
- Costs: $5 per NQ/ES round trip, $1.50 per micro, 1 tick of slippage on stops, time exits and market entries. These are placeholders.

## Pipeline
1. scripts/smt.c: the engine (swings, SMT state, setups, fills on 1-minute bars)
2. scripts/check_engine.py: a separate plain-Python version of the same rules, compared trade by trade, plus a look-ahead test
3. scripts/main.py: the six setups, day bootstrap, label-slide luck test, Holm
4. scripts/extras.py: next-hour survival, one confluence at a time, the "I know the close" test, the ES mirror
5. scripts/grid.py, kill.py: 972 versions, then nine tests on the best one
6. scripts/unplanned.py: checks added after the main result (equal distance, random filters)
7. scripts/bughunt.py: the look-ahead bug from the video, on purpose, next to the fix
8. scripts/propacct.py, prop2.py, grid_prop.py: every trade on a $100K account with $1,000 at risk, two-step challenge
9. scripts/recount.py: every trade counted again from the bars

## Headline results (results/)
| Setup | Average trade with SMT | Without SMT | Difference (R), 95% range |
| --- | --- | --- | --- |
| SMT alone (vs both markets agree) | −$160 | −$145 | −0.015 (−0.068 to +0.039) |
| Fair value gap | −$72 | −$15 | −0.057 (−0.119 to +0.006) |
| Inversion fair value gap | −$21 | −$26 | +0.003 (−0.087 to +0.098) |
| Order block | −$164 | −$115 | −0.046 (−0.175 to +0.080) |
| Breaker | −$104 | −$68 | −0.037 (−0.142 to +0.070) |
| Silver Bullet | −$58 | −$36 | −0.020 (−0.130 to +0.088) |

Dollars are per trade at $1,000 risk. Every range includes zero: no evidence that SMT helps, and none that it hurts.

- $100K challenge (+10%, +5%, out at −10% or −5% in a day): 13 of 144 accounts passed with SMT, 53 of 379 without. Starting on every possible morning instead gives a mixed picture: SMT passes slightly more often in four of six setups.
- 972 versions: SMT helps in 350, hurts in 622. The best one makes $11,350 on one contract and loses $28,854 at 1% risk. It passes 5 of 9 kill tests.
- The bug: sorting by signal time instead of fill time turned −$1,061,748 into +$604,880.
