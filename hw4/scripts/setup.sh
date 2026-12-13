#!/usr/bin/env bash
# Run once, inside the course container, from hw4/: downloads the traces and builds the given HW4 library
# (infra/build/libhw4_infra.so: warm-up frontend, refresh manager, activation counter, PARA, row-open-time cap).
# Every run of every task needs it. Your own Task 4 code is built separately (scripts/build_plugin.sh).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/get_traces.py
python3 scripts/make_hammer_trace.py traces/hammer.trace
cmake -S infra -B infra/build -DCMAKE_BUILD_TYPE=Release > /dev/null
cmake --build infra/build -j4
echo "setup done"
