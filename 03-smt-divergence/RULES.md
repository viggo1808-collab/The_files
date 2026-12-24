# SMT divergence: RULES, written before any result was computed
Written 2026-12-23. Nothing below changes after results are seen. Anything added later is labelled "extra, not planned".

## The question
ICT and his followers teach SMT as a confirmation, not an entry: when NQ and ES disagree at a swing, trust the reversal more.
So the test is not "is SMT a strategy". It is: does the SAME setup do better when SMT is there than when it is not?

## Data
- NQ and ES front month, 1-minute bars, Databento GLBX.MDP3, 7 Jun 2010 to 15 Dec 2023 (development data only).
- The last three years (from 16 Dec 2023) are sealed and not loaded. Holdout looks: 0.
- Sessions where the two front contracts are in different expiry months are dropped (never compare March with June).
- Trades are taken on NQ. ES is the second opinion. The mirror (trade ES, ask NQ) is a check.

## Base settings (everything below is described for shorts; longs are the exact mirror)
- Chart: 5 minutes. Only bars that exist in both markets.
- Swing high: a high above the 3 bars before it and not below the 3 bars after it. Known 3 bars later, not sooner.
- Old high: a swing high in NQ and one in ES at most 2 bars apart, same session, at most 48 bars old.
- Window: 8:30 to 11:00 New York (ICT's morning killzone for index futures). Setup complete and order filled inside it.
- Stop: 1 tick above the highest price of the last 12 bars (one hour).
- Target: 2R. Flat at 16:00. If stop and target are touched in the same minute, the stop counts. No target on the entry minute.
- Limit orders fill on touch and live 60 minutes.

## SMT (bearish), judged at the moment the setup completes
- One market has traded above its old high. The other has not (equal counts as "has not"). The break is at most 12 bars old.
- AGREE: both markets traded above their old high. NONE: neither did.
- The setup must form after the break's extreme.

## Setups
1. SMT ALONE: sell at the market when the extreme has held for 3 bars. Comparison: the same trade when both markets AGREE.
2. FVG: three candles down, candle 1's low above candle 3's high, middle candle red, formed on the way down from the last hour's high. Sell the retest of the near edge.
3. INVERSION FVG: an up gap from the rally (at most 12 bars old) gets a candle CLOSE below it, first time. Sell the retest from below, near edge. If several break at once, the lowest one.
4. ORDER BLOCK: a close below the last swing low before the high (structure shift). Block = last green candle at or before the high (at most 5 bars before). Sell the retest of its body's near edge.
5. BREAKER: NQ took its own old high; block = last red candle at or before the low between the old high and the new one; a close below that candle's low. Sell the retest of its body's near edge.
6. SILVER BULLET (file 01, unchanged rules and trades): SMT = ES has not taken its own version of the level NQ swept (yesterday's high, overnight high or opening-range high) when the gap completes.

## Costs
$5 per NQ or ES round trip, 1 tick on every stop, market entry and time exit. Placeholders, same as file 01.

## Main scoreboard: six cells, one per setup
- Score = average net result in R (after costs) of setups WITH SMT minus the same setups WITHOUT SMT.
- Range: 95%, resampling whole days, 10,000 times.
- Luck check: slide the SMT labels along the setups by a random amount inside each year, 10,000 times. This keeps the number of SMTs and how they cluster. It is a second opinion that knows nothing.
- p two-sided, Holm-corrected over the six.
- "SMT helps" = higher score and Holm p < 0.05. "Tradeable" = the SMT version also makes money after costs with its whole 95% range above zero. Anything else: "could be luck" / "no edge".

## Planned extras
- Does it mark the turn: NQ's move in the SMT direction 15, 30, 60, 120 minutes after the extreme is confirmed, in units of the average 5-minute range (last 50 bars), SMT vs AGREE. And how often the high survives the next hour.
- Which one lies: NQ took the high vs ES took the high.
- The confluence ladder, FVG and inversion FVG: all day, + killzone, + sweep, + SMT, + key level (the sweeping market also took yesterday's or the overnight high), + daily bias (yesterday's candle direction).
- The crystal ball: only trades in the direction the day really closed (8:30 to 16:00), with and without SMT. Cheating on purpose.
- Hindsight: share of days with at least one SMT setup that reached 2R.
- Same rules with ES traded and NQ as the second opinion.
- Grid: chart 1/3/5/15 min x swing 2/3/5 bars x target 1/2/3R x window 8:30-11:00, 9:30-15:00, 2:00-5:00 x entry edge/middle = 216 versions of setups 2 to 5, and 108 of setup 1. 972 versions. In how many does SMT help, and what does the best one survive?
- Kill tests on the best SMT version (highest Sharpe, at least 200 trades), the same nine as file 01.
- Money curves: one position at a time.
