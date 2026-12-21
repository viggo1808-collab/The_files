#!/bin/sh
# Step 1: Databento GLBX.MDP3 OHLCV-1m CSVs -> development-only outright bars.
# Drops calendar spreads (symbol contains "-") and every bar at or after 2023-12-16 UTC (the locked holdout).
# Prices are trimmed as text (no float conversion) so 0.25 ticks stay exact.
# usage: ./filter_raw.sh data/nq_dev_outrights.csv glbx-mdp3-*.ohlcv-1m.csv
out=$1; shift
echo "ts,open,high,low,close,volume,symbol" > "$out"
for f in "$@"; do
  awk -F, 'function t(x){ sub(/0+$/,"",x); sub(/\.$/,"",x); return x }
    NR>1 && index($10,"-")==0 && substr($1,1,10) < "2023-12-16" {
      printf "%s,%s,%s,%s,%s,%s,%s\n", substr($1,1,16), t($5), t($6), t($7), t($8), $9, $10 }' "$f" >> "$out"
done
