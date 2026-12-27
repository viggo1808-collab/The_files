#!/bin/bash
# Needs the minute files built by file 01: nq_front_dev.parquet, nq_dev_outrights.csv and the same two for es
# SB_DATA=/folder/with/those/files ./run_all.sh
set -e -o pipefail; cd "$(dirname "$0")"; mkdir -p data results; export SB_DATA="$(realpath "${SB_DATA:-../01-ict-silver-bullet/data}")"
gcc -O2 -shared -fPIC -o scripts/liblines.so scripts/lines.c -lm
python3 scripts/prep.py
for s in check_engine main recount her_year grid rest extra; do echo "== $s"; python3 scripts/$s.py | tee results/$s.txt; done
