#!/usr/bin/env bash
# CS 423 HW3: reproducibility entry point (a deliverable).
#
# THIS SCRIPT MUST REGENERATE EVERY NUMBER AND PLOT IN YOUR REPORT, with your plugin sources, from a fresh unzip
# of your submission, inside the course container, from the hw3/ directory:
#   docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/hw -w /hw s4lbot/cs423-gem5:v25.1.0.2 bash reproduce.sh
# JOBS=<n> runs n simulations in parallel (default 4; at most about 0.5 GB of memory each); add  -e JOBS=2  after "docker run" to use less memory.
#
# What it does: downloads the traces (if absent), builds your plugin, runs every line of jobs.txt, collects the alone
# IPCs, writes every table to tables.md (scripts/tables.py), and runs scripts/analysis.sh (you write it for Q4.4: it
# makes your plots). EXTEND jobs.txt (and analysis.sh) so that everything your report uses is regenerated.
# Example scripts/analysis.sh (one line per plot script you write):
#   python3 scripts/plot_cap.py        # for example, reads results/ and writes cap_sweep.png
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/get_traces.py
bash scripts/build_plugin.sh
bash scripts/run_jobs.sh jobs.txt
python3 scripts/collect_alone.py
python3 scripts/tables.py > tables.md
[ -f scripts/analysis.sh ] && bash scripts/analysis.sh
echo "reproduce.sh finished"
