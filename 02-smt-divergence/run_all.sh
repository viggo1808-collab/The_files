#!/bin/bash
# Needs the session files built by file 01 (scripts/prep_days.py and prep_days_es.py): days_dev.pkl and es_days_dev.pkl
# SMT_DAYS=/folder/with/those/two/files ./run_all.sh
set -e; cd "$(dirname "$0")"; mkdir -p data results; export SMT_DAYS="$(realpath "${SMT_DAYS:-../01-ict-silver-bullet/data}")"
gcc -O2 -shared -fPIC -o scripts/libsmt.so scripts/smt.c -lm
for s in check_engine main extras grid kill unplanned bughunt recount propacct prop2 grid_prop; do echo "== $s"; python3 scripts/$s.py; done
