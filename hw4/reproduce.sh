#!/usr/bin/env bash
# CS 423 HW4: reproducibility entry point (a deliverable).
#
# THIS SCRIPT MUST REGENERATE EVERY NUMBER AND PLOT IN YOUR REPORT, with your plugin source, from a fresh unzip of
# your submission, inside the course container, from the hw4/ directory:
#   docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/hw -w /hw s4lbot/cs423-gem5:v25.1.0.2 bash reproduce.sh
# JOBS=<n> runs n simulations in parallel (default 2; about 1.2 GB of memory each).
#
# What it does: downloads the traces and builds the given library (if needed), builds your plugin, runs every line of
# jobs/task*.txt, writes every table to tables.md, and runs scripts/analysis.sh, which draws
# the Task 3 figure (add a line there for any other plot script you write).
# If your report uses a run that no job file lists, add a line for it to that task's job file.
set -euo pipefail
cd "$(dirname "$0")"
bash scripts/setup.sh
bash scripts/build_plugin.sh
bash scripts/run_jobs.sh jobs/task1.txt jobs/task2.txt jobs/task3.txt jobs/task4.txt
python3 scripts/tables.py > tables.md
[ -f scripts/analysis.sh ] && bash scripts/analysis.sh
echo "reproduce.sh finished"
