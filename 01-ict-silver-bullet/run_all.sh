#!/bin/sh
# Rebuilds every result from the raw Databento files. Run from this folder.
# Needs: python3 with pandas, numpy, scipy, pyarrow.  Set NQ_RAW / ES_RAW to the folder with the raw CSVs.
set -e
NQ_RAW=${NQ_RAW:-.}; ES_RAW=${ES_RAW:-.}
mkdir -p data
./filter_raw.sh data/nq_dev_outrights.csv "$NQ_RAW"/glbx-mdp3-20100606-20161231.ohlcv-1m.csv \
  "$NQ_RAW"/glbx-mdp3-20170101-20211231.ohlcv-1m.csv "$NQ_RAW"/glbx-mdp3-20220101-20261217.ohlcv-1m.csv
python3 scripts/build_front.py data/nq_dev_outrights.csv data/nq_front_dev.parquet
python3 scripts/prep_days.py
python3 scripts/research.py      # canonical rules, 48-variant grid, hour placebo, per-year
python3 scripts/best.py          # kill tests on the best variant
python3 scripts/promise.py       # the "5 handles every day" test
python3 scripts/prop.py          # Topstep 50K Combine lens + coin flip
python3 scripts/examples.py      # finds clean example trades (3 May 2023 is the one in the video)
./filter_raw.sh data/es_dev_outrights.csv "$ES_RAW"/"glbx-mdp3-20100606-20161231.ohlcv-1m (1).csv" \
  "$ES_RAW"/"glbx-mdp3-20170101-20211231.ohlcv-1m (1).csv" "$ES_RAW"/"glbx-mdp3-20220101-20261217.ohlcv-1m (1).csv"
python3 scripts/build_front.py data/es_dev_outrights.csv data/es_front_dev.parquet
python3 scripts/prep_days_es.py
python3 scripts/es_check.py      # same rules on ES / MES
mkdir -p results && mv -f out_*.csv out_*.json results/
