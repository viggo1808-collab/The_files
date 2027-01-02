# The Backtest Files

Code and results for [The Backtest Files](https://www.youtube.com/@TheBacktestFiles) on YouTube.

Every file takes a trading strategy that's sold as "guaranteed", writes its rules down, codes them, and tests them on years of real market data with real costs. Every rule, number and line of code behind each video is here.

| File | Strategy | Market | Result after costs | Verdict |
| --- | --- | --- | --- | --- |
| [01](01-ict-silver-bullet) | ICT Silver Bullet | NQ futures, 2010–2023 | −$21,970 per contract, 2,967 trades | No edge |
| [02](02-smt-divergence) | SMT divergence, on six setups | NQ futures with ES, 2010–2023 | Five of six setups got worse with SMT, all within luck | No edge |
| [03](03-tori-trades) | Tori Trades trendlines, three setups | NQ and ES futures, 2010–2023 | Main setup: −$115 a trade over 208 trades. All six tests lose | No edge |
| [fix01](fix01-ict-silver-bullet) | Can the Silver Bullet be fixed? 559,440 versions | 37 futures markets, 2010–2026 | One version survived to 2023, then lost $27,793 on May 2023 to May 2026 | Not fixed |

## Rules for every file

- **Futures files: development data ends three years before the data does.** The last three years (from 16 Dec 2023 on NQ/ES) are sealed and are only opened in a final test, and only when announced.
- **Costs are always in.** Commissions plus slippage on stops and time exits.
- **The rules are coded as taught.** Where a rule is vague, the README of each file says how it was read.

## Data

The market data itself isn't in this repo: it is licensed (Databento GLBX.MDP3, OHLCV-1m). Each file's `run_all.sh` rebuilds every result from the raw downloads.

Not financial advice. Results come from historical data and don't predict future returns.
