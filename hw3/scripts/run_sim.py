#!/usr/bin/env python3
"""Run one Ramulator 2.1 simulation of the HW3 system and save its results as JSON.

Run inside the course container from the hw3/ directory. Examples:
  python3 scripts/run_sim.py --workloads mcf                          # one core, default system
  python3 scripts/run_sim.py --workloads mcf --rowpolicy closed
  python3 scripts/run_sim.py --workloads lbm --mapper BlockInterleave  # your mapper (plugin)
  python3 scripts/run_sim.py --mix P --scheduler FCFS                 # 4 cores, your FCFS (plugin)
  python3 scripts/run_sim.py --mix M --scheduler PARBS --param marking_cap=2
Default system: SimpleO3 cores at 3.2 GHz, shared last-level cache, one DDR3-1600K channel (8 Gb x8 chips, 1 rank),
scheduler FRFCFS-Textbook (given plugin; the lecture's FR-FCFS), row policy open, mapper RoBaRaCoCh, all-bank refresh, 10 million instructions per core.
The output file name is printed at the end (default: results/<workloads>__<scheduler>__<mapper>__<rowpolicy>__ch<N>.json;
each --param NAME=VALUE adds "__NAME=VALUE" before ".json", for example results/P__PARBS__RoBaRaCoCh__open__ch1__marking_cap=2.json).
"""
import argparse, ctypes, json, os, sys, time

HW = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PLUGIN = os.path.join(HW, "plugin", "build", "libstudent_ext.so")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--workloads", help="comma-separated workload names, one per core (e.g. mcf or mcf,lbm)")
g.add_argument("--mix", help="a mix name from configs/mixes.json (4 cores)")
ap.add_argument("--scheduler", default="FRFCFS-Textbook")
ap.add_argument("--mapper", default="RoBaRaCoCh")
ap.add_argument("--rowpolicy", choices=["open", "closed"], default="open")
ap.add_argument("--channels", type=int, choices=[1, 2, 4], default=1)
ap.add_argument("--param", action="append", default=[], help="scheduler/mapper parameter NAME=INTEGER (repeatable)")
ap.add_argument("--insts", type=int, default=10_000_000, help="instructions per core (default 10 million)")
ap.add_argument("--out", help="output JSON file")
a = ap.parse_args()

import ramulator

BUILTIN_SCHED = {"FRFCFS", "FRFCFSRowHit"}
BUILTIN_MAP = {"RoBaRaCoCh", "ChRaBaRoCo", "MOP4CLXOR"}
names = json.load(open(os.path.join(HW, "configs", "mixes.json")))[a.mix] if a.mix else a.workloads.split(",")
need_plugin = a.scheduler not in BUILTIN_SCHED or a.mapper not in BUILTIN_MAP
if need_plugin:
    if not os.path.exists(PLUGIN):
        sys.exit(f"{a.scheduler}/{a.mapper} is not built into Ramulator; build your plugin first: bash scripts/build_plugin.sh")
    ctypes.CDLL(PLUGIN, mode=os.RTLD_NOW | os.RTLD_GLOBAL)

# Each core gets its own 2 GiB slice of the physical address space, so that two cores never share data.
SLICE_BITS = 31
traces = []
for k, n in enumerate(names):
    src = os.path.join(HW, "traces", f"{n}.trace")
    if not os.path.exists(src):
        sys.exit(f"missing {src}; run: python3 scripts/get_traces.py {n}")
    if len(names) == 1:
        traces.append(src)
        continue
    dst = os.path.join(HW, "traces", "per-core", f"{n}.core{k}.trace")
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = f"{dst}.{os.getpid()}.part"  # private temporary name: parallel runs may build the same file
        with open(src) as f, open(tmp, "w") as o:
            for line in f:
                t = line.split()
                o.write(" ".join([t[0]] + [str((int(x) % (1 << SLICE_BITS)) + (k << SLICE_BITS)) for x in t[1:]]) + "\n")
        os.replace(tmp, dst)
    traces.append(dst)

params = {}
for p in a.param:
    k, v = p.split("=")
    params[k] = int(v)
max_addr = a.channels * (1 << 33)
fe = ramulator.frontend.SimpleO3(clock_ratio=4, traces=traces, num_expected_insts=a.insts,
                                 translation=ramulator.translation.NoTranslation(max_addr=max_addr))
dram = ramulator.dram.DDR3(org_preset="DDR3_8Gb_x8", timing_preset="DDR3_1600K")
sched = getattr(ramulator.scheduler, a.scheduler)() if a.scheduler in BUILTIN_SCHED else {"impl": a.scheduler, **params}
mapper = getattr(ramulator.addr_mapper, a.mapper)() if a.mapper in BUILTIN_MAP else {"impl": a.mapper, **params}
rowpol = ramulator.row_policy.Open() if a.rowpolicy == "open" else ramulator.row_policy.ClosedCAP(cap=1)
ctrl = ramulator.controller.GenericDDR(dram=dram, scheduler=sched, row_policy=rowpol, addr_mapper=mapper,
                                       refresh_manager=ramulator.refresh_manager.AllBank())
mem = ramulator.memory_system.GenericDRAM(clock_ratio=1, controllers=[ctrl] * a.channels,
                                          channel_mapper=ramulator.channel_mapper.CacheLineInterleave())
sim = ramulator.Simulation(fe, mem)
t0 = time.time()
sim.run()
wall = time.time() - t0
st = sim.stats
fs, ms = st["frontend"], st["memory_system"]
ctrls = ms["controller"] if isinstance(ms["controller"], list) else [ms["controller"]]
tot = lambda key: sum(c.get(key, 0) for c in ctrls)
cores = []
for i, n in enumerate(names):
    cyc = fs[f"cycles_recorded_core_{i}"]
    h, m, c = (tot(f"read_row_{x}_core_{i}") for x in ("hits", "misses", "conflicts"))
    cores.append({"workload": n, "cycles": cyc, "ipc": a.insts / cyc, "dram_reads": h + m + c,
                  "read_row_hits": h, "read_row_misses": m, "read_row_conflicts": c})
res = {"workloads": names, "mix": a.mix, "scheduler": a.scheduler, "mapper": a.mapper, "rowpolicy": a.rowpolicy,
       "channels": a.channels, "params": params, "insts_per_core": a.insts, "wall_seconds": round(wall, 2),
       "cores": cores,
       "memory": {"read_requests": tot("num_read_reqs"), "write_requests": tot("num_write_reqs"),
                  "row_hits": tot("row_hits"), "row_misses": tot("row_misses"), "row_conflicts": tot("row_conflicts"),
                  "avg_read_latency_mem_cycles": sum(c["avg_read_latency"] for c in ctrls) / len(ctrls),
                  "bandwidth_MBps": tot("total_throughput_MBps")},
       "scheduler_stats": {k: v for c in ctrls for k, v in (c.get("scheduler") or {}).items()} if isinstance(ctrls[0].get("scheduler"), dict) else {}}
tag = a.mix or "+".join(names)
pstr = "".join(f"__{k}={v}" for k, v in sorted(params.items()))  # e.g. --param marking_cap=2 -> "__marking_cap=2"
out = a.out or os.path.join(HW, "results", f"{tag}__{a.scheduler}__{a.mapper}__{a.rowpolicy}__ch{a.channels}{pstr}.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(res, open(out, "w"), indent=1)
for c in cores:
    print(f"core {cores.index(c)} {c['workload']:12} IPC {c['ipc']:.3f}  DRAM reads {c['dram_reads']}")
print(f"saved {os.path.relpath(out, HW)}  ({wall:.1f} s)")
