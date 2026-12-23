# Trump vs Elon: whose posts move crypto more?  RULES, written before any price was loaded
Written 2026-12-23. Nothing below changes after results are seen. Anything added later is labelled "extra, not planned".

## Posts
- Trump: Twitter archive (to 8 Jan 2021) + Truth Social (trumpstruth.org; CNN copy as backup). Elon: full tweet archive (IDs, UTC), cross-checked with Zenodo 14836471.
- Kept: a person's OWN posts, including quote posts with his own comment. Dropped: plain reposts, quotes with no comment, replies (text starting with @name), posts with no exact time.
- Clock: UTC, taken from the post ID. Same person, same minute = one event.
- Crypto post = matches the keyword list in counts.py (@handles ignored). "DOGE" from 19 Aug 2024 on counts only if another crypto word is present.

## Prices
- 1-minute bars, UTC, stamped at bar start. BTC-USD, ETH-USD, DOGE-USD from Coinbase. DOGE before 3 Jun 2021 from Binance DOGEUSDT, labelled.
- Missing minutes: last price carried forward, at most 5 minutes; a window that needs more is dropped.
- Usable start: BTC 1 Jul 2015, ETH 1 Jan 2017, DOGE 5 Jul 2019 (before that the minute bars are too thin).

## TEST 1: IMPACT
- Entry price = open of the first full minute AFTER the post. Move = absolute % change 5, 15 and 60 minutes later.
- Normal move = average absolute change of the same length over EVERY start minute in the same coin, same calendar month and same hour of day (the limit of unlimited random draws). Extra move = move minus normal move.
- Score = mean extra move. Reported for all own posts and for crypto posts, three coins, three lengths.
- MAIN SCOREBOARD = Bitcoin: 6 cells (all / crypto posts x 5, 15, 60 min). Most cells won takes Test 1; a 3-3 tie goes to 15 min, all posts.
- Two windows: FULL (each man's whole usable history) and HEAD-TO-HEAD (14 Feb 2022 to 22 Dec 2026, both active). HEAD-TO-HEAD decides "who wins now"; FULL is shown beside it.
- Luck check: move every post by the same random whole number of days (1 to 180, either way), keeping the clock time, 1,000 times. p = share of fakes at least as big. Confidence ranges: resample whole days.
- A cell where the two men differ by less than its 95% range is called "too close to call" on screen even if one is ahead.

## TEST 2: BOT BATTLE
- Era: 5 Jul 2019 to 22 Dec 2026 (all three coins have prices). Own posts with at least 4 words.
- A fresh AI sees numbered, shuffled texts from both men, no author, date or price, @names kept. Answers BUY, SHORT or SKIP, and one funny sentence for each trade. It also guesses the author.
- Coin: DOGE if the text names Dogecoin, ETH if it names Ethereum, otherwise BTC.
- Enter at the open of the first full minute after the post, exit 60 minutes later. One trade at a time; posts during a trade are ignored. $10,000 each, all-in, no leverage.
- Fees: 0.10% each way (fee and slippage). Shown with and without.
- Random bot: as many trades as the average of the two bots, random times in the era, random direction, Bitcoin, 1,000 runs, median shown.
- Second luck check: each bot's own trades with coin-flip directions, 1,000 runs.

## TEST 3: DIRECTION
- Share of the AI's trades that went its way, against 50%.
- A simple text model (word counts + logistic regression) per man, trained only on earlier years, predicts up/down over the next 60 minutes on Bitcoin. Scored on later years.
- Before vs after: extra move in the 60 minutes BEFORE a post, same method. If before is as big as after, he follows the market.

## PAPERS
- Repeat the main claim of the best paper found on Musk and crypto with our data, same period.

## VERDICT LANGUAGE
- p < 0.05 after Holm correction across the 12 main cells = "real". Otherwise "could be luck".
