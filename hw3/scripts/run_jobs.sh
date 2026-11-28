#!/usr/bin/env bash
# Run many simulations in parallel. Each non-empty, non-comment line of the job file holds the arguments of one
# run_sim.py call. Inside the container, from hw3/:
#   bash scripts/run_jobs.sh jobs.txt        # JOBS=4 runs four at a time (default 4)
# Every line runs again, and its result file is overwritten. Each run needs at most about 0.5 GB of memory;
# with 4 GB of Docker memory JOBS=4 is safe.
set -euo pipefail
cd "$(dirname "$0")/.."
JOBS="${JOBS:-4}"
grep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$' "$1" |
  xargs -P "$JOBS" -I{} bash -c 'python3 scripts/run_sim.py {} > /dev/null 2>&1 || { echo "FAILED: {}" >&2; exit 255; }'
echo "all jobs done"
