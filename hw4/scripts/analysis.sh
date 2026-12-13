#!/usr/bin/env bash
# Draws every figure of the report from results/. reproduce.sh runs this file; add a line here for any other
# plot script you write.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/plot_task3.py
