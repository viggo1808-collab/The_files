# Can the Silver Bullet be fixed? Rules, written before any result

Written 1 January 2027, before any version below was run. Follows the vault notes *Holdout protocol*, *Rules for the 46 markets*,
*Kill tests*, *Pre-registration and selection rules* and the cost rule of 25 December 2026.

## Data and years
- One-minute bars of the 46 markets, from 7 June 2010 (the start date of File 01) or the market's first day.
- **Search years:** to 31 December 2017. Everything is looked at, compared and chosen here.
- **Exam years:** 1 January 2018 to 3 May 2023. Opened once, after the finalists are frozen. Nothing is changed afterwards.
- **Locked years:** from 4 May 2023. Not loaded, not exported, not looked at. Only Viggo opens them.
- In the hunt: every market with at least two full search years. The micro contracts (MES, MNQ, MYM, M2K, MCL, MGC, SIL) have the same price
  as their big brother and are not hunted separately; RTY and KE start in 2017 and only join the exam of the one-rule-for-all version.
- Sessions in which the contract changes are skipped. Prices are never adjusted, filled or stretched.
- Already seen: the original rules on NQ and ES over all years to December 2023, 48 variants of them on NQ (File 01), and a 5-minute
  version on NQ (File 02). For NQ and ES the exam is therefore weaker evidence than for the other markets.

## The original (File 01), unchanged
Window one hour. Levels: yesterday's high and low (9:30 to 16:00 New York), the high and low since 18:00, and the 30 minutes before the window.
Trade against the latest sweep. First fair value gap after the sweep, inside the window. Limit order at the gap edge, filled before the
window ends. Stop one tick beyond the sweep extreme. One trade a window. Flat at 16:00 (London window: 9:00).
If stop and target are in the same minute, the stop counts.
Two things are stricter than in File 01: a limit order only fills when price trades one tick through it (vault rule), and costs follow the
rule of 25 December 2026 (NQ 17 dollars a round trip by day, 20 by night, stops one slippage extra; other markets from the cost table,
before 2021 from the year table).

## Money
100,000 dollar account, 1% risk: every trade risks 1,000 dollars between entry and stop, fractions of a contract allowed.
Result per trade = 1,000 x (points won / points risked) minus the cost of that many contracts.

## The sweep: 15,120 versions in every market
| Knob | Settings |
|---|---|
| Window (New York) | 3 to 4, 10 to 11, 14 to 15 |
| Candles | 1 minute, 5 minutes |
| Gap | any size, or at least as big as the average 1-minute candle of the 30 minutes before the window |
| Stop | as taught, or twice as far away |
| Exit | 1R, 2R, 3R, 2R with the stop to break-even at 1R, or no target and out at the close |
| Side | both, long only, short only |
| Days | all, no red folder, no CPI/jobs/Fed days, red folder only, no shock days, shock days only, no red folder and no shock |
| Trend | ignored, with it, against it |
| Costs | every trade, or only trades where costs are at most 10% of the risk |

- **Red folder day:** a day with at least one US release that Forex Factory marks as high impact.
- **Shock day:** known half an hour before the window: yesterday's range (9:30 to 16:00) or the range since 18:00 is at least twice its average
  of the 20 days before.
- **Trend:** yesterday's close above or below its average of the last 50 sessions, contract changes taken out.

## Diagnosis (search years only)
Long and short, costs, news, shock, trend, gap size, kind of level, hour, weekday and so on, first on NQ, then on all markets together.
"What should weigh more": a straight-line score over the ingredients below, fitted on all markets in the search years with the original
settings, 10 to 11. In the exam it may only take the trades whose score is in the top fifth of the search years.
Ingredients: long; with the trend; red folder; CPI/jobs/Fed; shock; big gap; cost share of the risk; level is yesterday's, overnight or
the half hour before; sweep less than 10 minutes old; retest within 5 minutes; both sides swept before; first half of the hour; Monday; Friday.

## Finalists, chosen on the search years
Highest t-value of the result per trade after costs, at least 100 trades in the search years.
- **Door 1:** the best NQ version (1).
- **Door 2:** the best version of every market (one each).
- **Door 3:** the best single version when all markets trade it at once (1, t-value of the daily total).
- **Door 4:** the weighted score (1).

## What counts as fixed
In the exam years, all of these:
1. at least 50 trades and a profit after costs;
2. not luck: one-sided p at most 0.05, Holm-corrected within its door;
3. still a profit at exactly double costs;
4. still a profit when entering one minute late;
5. still a profit without the best 5% of trades;
6. at least half of its neighbours (one knob moved one step) make a profit too.
All six: **FIXED**. 1, 3, 4 and 5 but not 2: **MAYBE**. Anything else: **NOT FIXED**.

## Luck check
The whole hunt is repeated at least 200 times with a coin choosing the direction of every trade: same entries, same stops, same
settings, same costs, markets of one group get the same coin on the same day. Question: how often does the coin's best version look
as good as the real best one?

## Guesses, written before
The search finds something that looks great in nearly every market. About 4 in 10 finalists make money in the exam. Door 1 fails.
No door is FIXED; at most one market is MAYBE. Trend and cost share matter most, red folder hardly at all.
