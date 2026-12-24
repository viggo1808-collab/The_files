# Prop account test: rules, written before it was run
Added 2026-12-23 at Viggo's request, after the main SMT results were known. The trades, setups and SMT labels do not change.

- Account: $100,000. Risk per trade: 1% of the starting balance, $1,000, every trade.
- Size: as many contracts as fit in $1,000 of stop distance, rounded down to whole micros. Every full ten micros is traded as one NQ.
- Costs: $5 per NQ, $1.50 per MNQ round trip, 1 tick on every stop, market entry and time exit.
- One position at a time.
- Challenge (the common two-step 100K rules): phase 1 +$10,000, phase 2 +$5,000. Out at -$10,000 in total or -$5,000 in one day. At least 4 trading days per phase, no deadline. Phase 2 starts fresh the next session.
- Pass rate: a new challenge started on every session that still has a trade after it; unfinished ones are left out and counted.
- Straight run: buy a challenge, trade it until it passes or dies, then buy the next one the next session. Count bought, passed, blown.
- Same thing for the setups without SMT, and for a coin: one in three wins at 2R, no costs, as many trades a day as the setup.
- Total: what $1,000 of risk on every trade adds up to with no account rules.
