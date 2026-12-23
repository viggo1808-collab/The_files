# Changes after the rules were locked (all logged)
1. 2026-12-23, after the first Bitcoin run: Coinbase has a broken print on 2017-04-15 around 23:01 UTC (Bitcoin at $0.06). General fix for all coins: drop any minute whose open or close is more than 50% away from the median of the surrounding 11 minutes. Head-to-head window (2022-26) not affected.
2. Same-minute duplicates: one post per man per minute (as in the rules). The bot reads the first post of that minute.
