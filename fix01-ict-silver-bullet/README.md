# Fix 01: can the ICT Silver Bullet be fixed?

[File 01](../01-ict-silver-bullet) found no edge in the Silver Bullet. The answers were always the same: only go long, skip the news, trade with the trend, try another market. So this tries all of it: 15,120 versions in each of 37 futures markets, 559,440 in total.

- **Search years**, 7 June 2010 to 31 December 2017: everything is compared and picked here.
- **Exam years**, 1 January 2018 to 3 May 2023: opened once, after the finalists were frozen.
- **Locked years**, 4 May 2023 to 1 May 2026: opened once, on 2 January 2027, and only for the one version that was left.

**Result: not fixed.** One version survived the exam. It died on the locked years.

## Run it

    FUTURES_1MIN=/folder/with/SYMBOL_1min.csv ./run_all.sh

Python 3 with pandas, numpy, scipy and numba. The minute data is licensed, so it isn't here. `ext/ff.csv` is the open Forex Factory calendar, 2007 to 2025 ([download](https://huggingface.co/datasets/Ehsanrs2/Forex_Factory_Calendar)). `tables/red_open.csv` already has the red folder days of the locked years, so `news_open.py` only has to run if you want to build it yourself.

| Script | What it does |
| --- | --- |
| `core.py` | the engine: sweep, gap, retest, exits, costs |
| `build.py` | every trade of every version |
| `diag.py` | what was wrong: long, short, costs, news, hour, weekday |
| `sweep.py` | the 559,440 versions, and the same hunt with a coin |
| `score.py` | what should weigh more |
| `exam.py`, `after.py` | the exam |
| `accounts.py` | one change at a time, $100K challenges, curves |
| `open_vault.py` | the locked years |
| `check01.py`, `check_engine.py`, `recount.py` | checks against file 01's engine |

## The rules

`RULES.md` was written and hashed before any result, `OPENING.md` before the locked years were opened. `FROZEN.sha256` and `OPENING.sha256` are the hashes from those moments. The scripts were cleaned up afterwards (layout, comments, folder paths), so their hashes don't match anymore. The results do: every file in `results/` comes out the same with the scripts that are here.

Every trade risks $1,000 of a $100,000 account. A round trip costs $17 on NQ and ES by day and $20 by night, other markets are in `tables/costs_46_markets.csv`. Stops pay one extra slippage. A limit order only fills when price trades one tick through it.

## As taught

| | NQ | All 37 markets |
| --- | --- | --- |
| Trades | 2,719 | 81,368 |
| Winners | 33.2% | 30.3% |
| Average trade | −$209 | −$432 |
| $100K challenges bought / passed / blown | 67 / 3 / 63 | 3,428 / 18 / 3,376 |

## One change at a time

Average trade on NQ, 2010 to May 2023. All 19 changes lose (`results/knobs.csv`).

| Change | Average trade |
| --- | --- |
| Long only / short only | −$167 / −$246 |
| The exact opposite | −$143 |
| No red folder days / only red folder days | −$187 / −$223 |
| No shock days / only shock days | −$220 / −$97 |
| With the trend | −$167 |
| London, 3 to 4 | −$587 |
| Stop twice as wide | −$154 |
| 5-minute candles | −$78 |

**What should weigh more?** Of 15 ingredients, one had a clear effect in both periods: how much of the risk goes to costs. Every extra 10% costs about $180 a trade (−$182 in the search years, −$177 in the exam years).

## All versions at once

151,670 versions had at least 100 trades in the search years and 6,412 of them made money. The best version of each of 36 markets made $129 a trade there and lost $137 a trade in the exam. 5 of the 36 made money in the exam.

| Finalist | Exam | Verdict |
| --- | --- | --- |
| Best NQ version | +$7 a trade, −$21 at double costs | Not fixed |
| One version for all markets | −$167 a trade | Not fixed |
| Weighted score | −$115 a trade | Not fixed |
| Best version of each market | 35 not fixed, 1 maybe | See below |

**The maybe was the Dow (YM):** 10 to 11, 5-minute candles, 3R, only on red folder days, only against the trend, only when costs are at most 10% of the risk. It made $236 a trade in the search (160 trades) and $236 a trade in the exam (112 trades). It passed five of the six marks. It failed the luck test: p = 0.06, and 1.0 after correcting for 36 tries.

## The locked years

| | The Dow version, 4 May 2023 to 1 May 2026 |
| --- | --- |
| Trades / winners | 73 / 15 |
| Result | −$27,793, −$381 a trade |
| At double costs / one minute late / without the best 5% | −$433 / −$366 / −$574 |
| Neighbours that make money | 4 of 12 |
| $100K challenges bought / passed / blown / open | 4 / 0 / 3 / 1 |
| Coins that did at least as well | 90% of 20,000 |
| Marks passed | 0 of 6 |

The Silver Bullet as taught lost $133 a trade on the Dow in the same years (640 trades).

Over all 16 years the version is still up $36,324. That's what you get when you pick it on the years where it won.

## Luck

The whole NQ hunt was repeated 1,000 times with a coin picking the direction. In 95.7% of them the coin's best version was at least as good as the real one. In the exam, a coin leaves at least one survivor among the 36 in 78% of the tries (without the one-minute-late mark).

## Checks

- 2,783 of 2,783 trades are identical to file 01's engine. 47 contract-change days are skipped here on purpose.
- Other windows, candles and targets on NQ and ES: 17,075 of 17,076 trades are identical to it.
- 2,900 exits walked again with a slow plain loop: 0 different.
- NQ and the Dow version counted again with separate code: −$567,058 against −$567,870, and +$64,360 against +$64,117. Locked years: −$27,771 against −$27,793.
- All 413 jobs reports, CPI releases and FOMC decisions are on the right day. The calendar file first gave some of them a day early. That was fixed before the test.

## What this does not show

- This is one exact way of writing the Silver Bullet down. Traders who pick their setups by eye do something else.
- Parts of the NQ and ES exam years were already seen in files 01 and 02, so the exam is weaker evidence there.
- Forex Factory's open file stops on 7 April 2025. After that, red days come from the Babypips calendar. Where both exist they agree on 122 of 131 weekdays. $20,614 of the loss came before the switch, $7,179 after it.
- Only the Dow was opened. The Silver Bullet hasn't been tested on the newest years of any other market.

Historical simulation, not financial advice.
