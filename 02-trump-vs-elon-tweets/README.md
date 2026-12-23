# 02 · Trump vs Elon: whose tweets move crypto more?

90,809 own posts (no replies, no plain reposts), 1-minute crypto prices, rules locked before any price was loaded ([RULES.md](RULES.md), hash in RULES.sha256, two logged changes in RULES_LOG.md).

| | Trump | Elon |
| --- | --- | --- |
| Own posts | 65,457 (May 2009 to 22 Dec 2026) | 25,352 (Jun 2010 to 22 Dec 2026) |
| Posts about crypto | 37 | 85 |
| Replies thrown out | not counted | 65,009 |

## Verdict
**Elon wins, on Dogecoin, mostly in 2020 and 2021. On Bitcoin it is too close to call. Neither man's posts tell you which way the price goes.**

### Round 1: Bitcoin, both active (14 Feb 2022 to 22 Dec 2026)
Extra move = absolute move after the post minus the normal move of the same coin, month and hour of day.

| | 5 min | 15 min | 60 min |
| --- | --- | --- | --- |
| All posts, Trump (n 25,530) | **0.0047%** | **0.0060%** | 0.0105% |
| All posts, Elon (n 21,376) | 0.0029% | 0.0046% | **0.0151%** |
| Crypto posts, Trump (n 36) | 0.098% | 0.150% | **0.234%** |
| Crypto posts, Elon (n 33) | **0.120%** | **0.254%** | 0.160% |

Three cells each. The tie-break set in advance (15 min, all posts) goes to Trump by 0.0013 percentage points; the 95% range of that difference is -0.0073 to +0.0105, so every cell is "too close to call".
After Holm correction the crypto posts of both men are real at 5 minutes (p 0.012 each) and 15 minutes (0.048 and 0.012), not at 60. In the hour *before* a post Bitcoin already moves almost as much as in the hour after.

### Round 2: Dogecoin
Elon's 80 crypto posts since July 2019: +1.50% extra move in 5 minutes, 4.6 times normal. The best of 360 wrong-date versions reaches 0.29%.
"One word: Doge" (20 Dec 2020, 09:30:04 UTC): +6.6% in 5 minutes, +16.5% in an hour. Ante (2021) measured +8.2% and +17.3%.
It faded: extra one-hour move 7.4% (2020), 2.3%, 1.4%, 1.1%, 1.1%, 0.6%, 0.2% (2026). Small samples: 4, 40, 8, 3, 4, 5, 16 posts.

### Round 3: two trading bots
An AI read 41,694 posts from both men, shuffled, without names, dates or prices, and answered BUY, SHORT or SKIP. One trade at a time, one hour each, $10,000, 5 Jul 2019 to 22 Dec 2026.

| | Trades | Right | Before fees | After 0.10% per side |
| --- | --- | --- | --- | --- |
| Trump bot | 5,323 | 50.8% | $5,829 | $0.14 |
| Elon bot | 5,364 | 51.0% | $12,977 | $0.28 |
| Random bot (median of 1,000) | 5,344 | | $8,705 | $0.20 |

81% of random bots beat the Trump bot, 22% beat the Elon bot. A text model trained on every post gets 49.9% (Trump) and 50.1% (Elon) right on later years.

## Weak spots
- The AI still guessed the author on 95% of its trades, so "blind" is only partly true, and it may know famous events. It did not help.
- The bot reads only the first 300 characters. That is why it shorted the 9 Apr 2025 tariff pause: the word PAUSE is character 828.
- Asked twice, it picked the same side 88% of the time when it traded both times, but it often changed its mind on trade or skip.
- Few crypto posts per year. Big single moves are often coincidence: Trump's biggest Dogecoin "win" ("AMERICA FIRST!", 3 Apr 2023, +31.1%) is Twitter swapping its logo for the Doge dog within the same hour (the price jumps 33 minutes after the post).
- Dogecoin before 3 Jun 2021 is Binance DOGEUSDT, after that Coinbase.

## Files
- results/top10_moves_*.csv: the ten biggest one-hour moves after a post, per man, for crypto posts and for all posts
- results/bot_trades_*.csv: every trade with post ID, time, side, result and the bot's reason
- bot/labels.csv.gz: all 17,698 BUY and SHORT calls. bot/ANALYST_BRIEF.md: what the AI was told
- charts/: equity race, average move after a post, impact by year

## Run it
    pip install pandas numpy scipy scikit-learn pyarrow requests cairocffi uharfbuzz
    python scripts/get_cb.py; python scripts/get_truth2.py; python scripts/prep_posts.py; python scripts/px.py
    python scripts/test1.py; python scripts/build_bot.py; python scripts/test2.py; python scripts/test3.py; python scripts/verify.py

## Sources
Posts: Trump tweets [fschlatt/trump-tweets](https://huggingface.co/datasets/fschlatt/trump-tweets) (CC0), Truth Social via [trumpstruth.org](https://trumpstruth.org), Musk [Zenodo 14836471](https://zenodo.org/records/14836471) (CC BY 4.0) and [cmj/elontweets](https://github.com/cmj/elontweets) (used for exact times and recent posts, not republished here). Times come from the post IDs.
Prices: Coinbase Exchange public candles, Binance public data (DOGEUSDT).
Papers: Ante, "How Elon Musk's Twitter activity moves cryptocurrency markets" (2021, 2023).

Not financial advice. Not about politics.
