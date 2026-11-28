# HW3 starter: DRAM and memory scheduling (Ramulator 2.1)

Everything runs inside the course container. Required: Docker with about 4 GB of memory and about 1 GB of free disk
for the traces (the download is about 300 MB). From this directory (`hw3/`):

```sh
docker pull s4lbot/cs423-gem5:v25.1.0.2
docker run --rm -it -u "$(id -u):$(id -g)" -v "$PWD":/hw -w /hw s4lbot/cs423-gem5:v25.1.0.2
                                                   # a shell inside the container, this folder mounted at /hw
# --- the commands below run inside that shell ---
python3 scripts/get_traces.py                      # once: downloads the public traces (needs the network)
bash scripts/build_plugin.sh                       # builds plugin/src/*.cpp into plugin/build/libstudent_ext.so
python3 scripts/run_sim.py --workloads libquantum  # smoke test: one core, about 2 seconds
```

The smoke test prints one line per core and the name of the result file, for example
`core 0 libquantum  IPC 1.306  DRAM reads 250008` and `saved results/libquantum__FRFCFS-Textbook__RoBaRaCoCh__open__ch1.json`. Runs longer than 10 million cycles also print `Processor Heartbeat` progress lines; ignore them.

On Windows (PowerShell), drop the `-u` option and write `${PWD}` instead of `$PWD`:
```sh
docker run --rm -it -v "${PWD}:/hw" -w /hw s4lbot/cs423-gem5:v25.1.0.2
```
The handout's zip and self-check commands are bash commands: on Windows, run them in WSL or Git Bash.
Files you create in the container belong to your user on the host.

## What is here

| Path | What it is |
|---|---|
| `plugin/src/frfcfs_textbook.cpp` | the lecture's FR-FCFS (row hit, then timing-ready, then oldest). **Given, complete.** Registered as `FRFCFS-Textbook`; the default scheduler |
| `plugin/src/fcfs.cpp` | skeleton for task 3.1 (search for `TODO`) |
| `plugin/src/block_interleave.cpp` | skeleton for task 2.1 |
| `plugin/src/parbs.cpp` | skeleton for task 4.1: gives the marked-request set, the batch trigger and helpers; you write marking and the priority order |
| `plugin/CMakeLists.txt` | builds every `plugin/src/*.cpp` into one library. A new `.cpp` file you add (for example your own mapper) is picked up automatically |
| `scripts/get_traces.py` | downloads the 12 public workloads at pinned versions, checks them, keeps up to 11 million instructions of each (h264-decode has about 2.9 million; a trace that ends early restarts) |
| `scripts/run_sim.py` | one simulation, saved as JSON in `results/` (`--help` lists every option) |
| `scripts/run_jobs.sh` | runs the lines of a job file (`jobs.txt`) in parallel |
| `scripts/collect_alone.py` | collects the alone IPCs into `alone_ipc.json` |
| `scripts/metrics.py` | the five multiprogram metrics. The formulas are task 3.2 |
| `scripts/tables.py` | prints every table of the report from `results/` (Markdown), using your `metrics.py` |
| `configs/mixes.json` | the three 4-core mixes P, M, V (core 0 to core 3) |
| `jobs.txt`, `reproduce.sh` | the reproducibility entry point; extend them (see the handout) |
| `report/report-template.md`, `AI_USAGE.md` | report skeleton and GenAI usage log |

## Daily use

- Rebuild after every edit of a `.cpp` file: `bash scripts/build_plugin.sh` (a few seconds; compiler errors appear here).
- A run with a plugin component needs the library: `run_sim.py` loads it by itself and tells you if it is missing.
  Components given by name: schedulers `FRFCFS-Textbook` (default), `FCFS` and `PARBS` (yours);
  mappers `RoBaRaCoCh` (default), `ChRaBaRoCo`, `MOP4CLXOR` (built in) and `BlockInterleave` (yours). Your own mapper or
  scheduler is selected with the name you register in its `.cpp` file (`RAMULATOR_REGISTER_IMPLEMENTATION...(..., "Name")`).
- Parameters of your components: `--param NAME=INTEGER` (repeatable), read in the C++ with
  `RAMULATOR_PARSE_PARAM(m_x, int, "NAME").default_val(5);` inside `init()` (see `parbs.cpp`).
  Parameters are part of the result file name, so runs with different parameters do not overwrite each other:
  `--param marking_cap=2` saves `results/P__PARBS__RoBaRaCoCh__open__ch1__marking_cap=2.json` (each parameter adds
  `__NAME=VALUE` before `.json`).
- Traces for the 4-core mixes are copied once into `traces/per-core/` (each core gets its own address slice).
- Runtimes: one core 0.2 to 7 s; a 4-core mix 2 to 40 s alone (mix M is the slowest), longer when runs share the
  machine. Everything in the handout takes about 5 minutes of simulation. Use `JOBS=4 bash scripts/run_jobs.sh jobs.txt`
  for many runs; it reruns every line (and overwrites those results), so run new lines with `run_sim.py` or a separate
  job file, then add them to `jobs.txt`. After you change a `.cpp` file, rebuild and rerun every run that uses it. Each run needs at most about 0.5 GB of memory.
- Plots: Python 3 with `matplotlib` and `numpy` is installed in the container.
- `traces/` and `results/` are yours to keep (do not put the traces in your submission; see the handout).
