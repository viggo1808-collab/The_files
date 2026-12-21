# 01 · ICT Silver Bullet

Development data only: NQ/ES 1-minute bars, Databento GLBX.MDP3, 7 Jun 2010 to 15 Dec 2023.
The holdout (ts_event >= 2023-12-16 UTC) is never loaded: filter_raw.sh drops those rows before anything else runs.
Holdout looks to date: 0.

## Run it
    NQ_RAW=/path/to/nq_csvs ES_RAW=/path/to/es_csvs ./run_all.sh
Python 3 with pandas, numpy, scipy and pyarrow. Results land in results/ (the ones in the video are already there).

## Pipeline
1. filter_raw.sh: outright contracts only (calendar spreads dropped), ts < 2023-12-16, prices kept exact
2. scripts/build_front.py: front month = the previous session's volume leader (no look-ahead); session date = NY time + 6h
3. scripts/prep_days.py (prep_days_es.py for ES): per-session arrays + prior-day RTH high/low of the same contract
4. scripts/engine.py: the rules (docstring at the top), cost model, stats
5. scripts/research.py: canonical result, 48-variant grid, hour placebo, per-year results
6. scripts/best.py: kill tests on the best variant (costs, delay, parameter fragility, concentration, deflated Sharpe, periods)
7. scripts/promise.py: "a 10-11 FVG delivers 5 handles every day" in hindsight, then traded with his stop and 5/10-handle targets
8. scripts/prop.py: Topstep 50K Combine lens (simplified: closed-trade P&L, one trade a day) vs a zero-edge coin flip
9. scripts/es_check.py: the same rules on ES/MES, not refitted
10. scripts/examples.py: picks clean example trades for the chart

## The rules as coded
Window 10:00-11:00 New York (DST aware). Liquidity = prior-day RTH high/low, overnight high/low (18:00 to 9:30), 9:30-10:00 range.
Bias opposite the most recent sweep. First 1-minute fair value gap after the sweep, inside the window.
Limit entry at the gap edge on the retest, must fill by 11:00. Stop 1 tick beyond the sweep extreme. Target 2R.
One trade a day, flat by 16:00. If stop and target are hit in the same minute, the stop counts first.

## Costs
Placeholders: NQ/ES $5, MNQ/MES $1.50 per round turn, plus 1 tick of slippage on stops and time exits.

## Headline results (results/)
As taught: 2,967 trades, 35.4% winners, -$21,970 per NQ contract (MNQ -$5,164), Sharpe -0.17, max drawdown -$36,335.
Before costs +$3,045; fees and slippage $25,015. Best of 48 variants: Sharpe 0.70, passes 3 of 9 kill tests.
Topstep 50K pass rate: 15.8% (coin flip 17.0%).
