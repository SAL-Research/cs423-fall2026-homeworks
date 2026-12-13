#!/usr/bin/env bash
# Run the lines of one or more job files in parallel. Each non-empty, non-comment line holds the arguments of one
# run_sim.py call. Inside the container, from hw4/:
#   bash scripts/run_jobs.sh jobs/task1.txt                 # JOBS=2 (default) runs two at a time
#   JOBS=4 bash scripts/run_jobs.sh jobs/task*.txt
# A run whose result file exists already is skipped (run_sim.py reuses it), so running a job file twice is cheap.
# Each run of mix Y needs about 1.2 GB of memory; use JOBS=3 or 4 only if Docker has at least 6 GB.
set -euo pipefail
cd "$(dirname "$0")/.."
JOBS="${JOBS:-2}"
# A failed run prints its last lines (the error) and does not stop the other runs.
if cat "$@" | grep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$' | sort -u |
  xargs -P "$JOBS" -I{} bash -c 'out=$(python3 scripts/run_sim.py {} 2>&1) && echo "$out" | tail -1 ||
    { echo "FAILED: {}" >&2; echo "$out" | tail -5 | sed "s/^/    /" >&2; exit 1; }'; then
  echo "all jobs done"
else
  echo "some jobs FAILED (see the messages above); fix them and run the job file again" >&2
  exit 1
fi
