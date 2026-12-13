# HW4 starter: memory robustness (refresh and read disturbance), Ramulator 2.1

Everything runs inside the course container, as in HW3. Required: Docker with at least 4 GB of memory, and about
1 GB of free disk for the traces (the download is about 75 MB). From this directory (`hw4/`):

```sh
docker pull s4lbot/cs423-gem5:v25.1.0.2
docker run --rm -it -u "$(id -u):$(id -g)" -v "$PWD":/hw -w /hw s4lbot/cs423-gem5:v25.1.0.2
                                              # a shell inside the container, this folder mounted at /hw
# --- the commands below run inside that shell ---
bash scripts/setup.sh                         # once: downloads the traces, builds the given HW4 library
python3 scripts/run_sim.py --workload hammer  # smoke test: about 1 minute
```

The smoke test ends with a line like `saved results/hammer__ref1x__none.json  (45 s)`. Long runs also print
`Processor Heartbeat` progress lines; ignore them.

On Windows (PowerShell), drop the `-u` option and write `${PWD}` instead of `$PWD`:
```sh
docker run --rm -it -v "${PWD}:/hw" -w /hw s4lbot/cs423-gem5:v25.1.0.2
```
The handout's zip and self-check commands are bash commands: on Windows, run them in WSL or Git Bash.

## What is here

| Path | What it is |
|---|---|
| `scripts/run_sim.py` | one simulation, saved as JSON in `results/` (`--help` lists every option) |
| `jobs/task1.txt` ... `jobs/task4.txt` | the runs of each task, one `run_sim.py` argument line per run. `jobs/task3.txt` needs your values of p |
| `scripts/run_jobs.sh` | runs the lines of one or more job files in parallel |
| `scripts/tables.py` | prints the tables of every task from `results/` (`python3 scripts/tables.py 3` prints only Task 3) |
| `plugin/src/para_weighted.cpp` | **Task 4: your code** (search for `TODO`). Built by `scripts/build_plugin.sh` into `plugin/build/libstudent_ext.so` |
| `scripts/plot_task3.py` | draws the Task 3 figure from your results (`report/fig_task3_slowdown.png`, `.pdf`) |
| `scripts/analysis.sh` | runs every plot script; `reproduce.sh` runs it. Add a line for any plot script you write |
| `infra/src/` | the given HW4 library, built once by `scripts/setup.sh`. **Do not edit.** `para.cpp` is PARA; read it before Task 4 |
| `scripts/setup.sh`, `scripts/get_traces.py`, `scripts/make_hammer_trace.py` | setup: the traces of mix Y and the hammer trace |
| `configs/mixes.json` | mix Y: leslie3d, xalancbmk, omnetpp, lbm (core 0 to core 3) |
| `reproduce.sh`, `report/report-template.md`, `AI_USAGE.md` | deliverables (see the handout) |

## Daily use

- **Every run reuses an existing result.** The result file name comes from the configuration, for example
  `results/Y__ref1x__PARA-p0.05.json`. If that file exists, `run_sim.py` prints `cached: ...` and does not run again.
  Several tasks list the same run (for example the baseline `--workload Y`); it runs only once. Add `--force` to run
  a configuration again (not needed after a change of your Task 4 code; see below).
- **Tasks are independent.** Each task's job file lists every run it needs. You can do the tasks in any order.
- **Only Task 4 uses your plugin.** Runs with `--mitigation PARAWeighted` load `plugin/build/libstudent_ext.so`; no
  other run does. After every edit of `para_weighted.cpp`: `bash scripts/build_plugin.sh`, then run the
  PARAWeighted line again. `run_sim.py` notices that your plugin changed and runs it again (no `--force` needed).
- **Run time.** One run of mix Y takes 2 to 3 minutes and needs about 1.2 GB of memory; a hammer run takes about
  1 minute. Every run first warms up the caches and the DRAM (30 million instructions per core), then measures 150
  million instructions per core; you do not need to change that. `JOBS=2 bash scripts/run_jobs.sh jobs/task1.txt`
  runs two at a time (use JOBS=3 or 4 only if Docker has at least 6 GB of memory).
- Plots: Python 3 with `matplotlib` and `numpy` is installed in the container.
- `traces/` and `results/` are yours to keep (do not put the traces in your submission; see the handout).
