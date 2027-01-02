#!/bin/bash
# FUTURES_1MIN=/folder/with/SYMBOL_1min.csv ./run_all.sh
# also needed: ext/ff.csv, the Forex Factory calendar (link in the README)
set -e -o pipefail
cd "$(dirname "$0")"
mkdir -p data results

[ -f data/NQ.npz ] || python3 scripts/export.py $(tail -n +2 tables/costs_46_markets.csv | cut -d, -f1)
python3 scripts/news.py                      # red folder days
python3 scripts/check01.py                   # same trades as file 01?
python3 scripts/build.py search              # every trade of every version, 2010 to 2017
python3 scripts/diag.py                      # what was wrong
python3 scripts/sweep.py "${COINS:-1000}"    # 559,440 versions, then the same hunt with a coin
python3 scripts/score.py                     # what should weigh more

# the exam, 2018 to 3 May 2023
python3 scripts/build.py exam
python3 scripts/exam.py
python3 scripts/after.py
python3 scripts/accounts.py

# checks
python3 scripts/check_engine.py
python3 scripts/recount.py

# the locked years. data_open/YM.npz is made with export.py, only YM, end date moved to 1 May 2026
python3 scripts/open_vault.py known
[ ! -f data_open/YM.npz ] || python3 scripts/open_vault.py open
