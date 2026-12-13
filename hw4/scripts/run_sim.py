#!/usr/bin/env python3
"""Run one Ramulator 2.1 simulation of the HW4 system and save its results as JSON in results/.

Run inside the course container, from the hw4/ directory. Examples:
  python3 scripts/run_sim.py --workload Y                                  # the baseline
  python3 scripts/run_sim.py --workload Y --refresh off                    # no refresh at all
  python3 scripts/run_sim.py --workload Y --refresh-rate 2                 # refresh twice as often
  python3 scripts/run_sim.py --workload hammer                             # the hammer trace, no mitigation
  python3 scripts/run_sim.py --workload Y --mitigation PARA --p 0.05
  python3 scripts/run_sim.py --workload Y --mitigation PARA --p 0.05 --tmro 96    # rows close after 96 ns at most
  python3 scripts/run_sim.py --workload Y --mitigation PARAWeighted --p 0.05      # your Task 4 plugin

System: 4 out-of-order cores at 4 GHz with a shared last-level cache (2 MB per core); one DDR4-3200 channel with two ranks of
8 Gb x8 chips; FR-FCFS scheduling; open-row policy; all-bank refresh every 7.8 us (64 ms for all rows).
Every run first warms up (30 million instructions per core), then measures 150 million instructions per core.
The activation counter is on in every run.

Result file: results/<workload>__<refresh>__<mitigation>.json, for example results/Y__ref1x__none.json or
results/Y__ref1x__PARA-p0.05-tmro96.json. If that file exists already, the run is skipped and the file is reused
(the same configuration gives the same result); --force runs it again. A PARAWeighted result is reused only if your
plugin library has not changed since that run; after you rebuild a changed plugin, the run happens again.
"""
import argparse, ctypes, hashlib, json, os, sys, time

HW = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
INFRA = os.path.join(HW, "infra", "build", "libhw4_infra.so")
PLUGIN = os.path.join(HW, "plugin", "build", "libstudent_ext.so")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--workload", required=True, help="Y (the 4-core mix in configs/mixes.json) or hammer (1 core)")
ap.add_argument("--refresh", choices=["on", "off"], default="on")
ap.add_argument("--refresh-rate", type=int, choices=[1, 2, 4], default=1,
                help="refresh K times as often as the default (tREFI / K)")
ap.add_argument("--mitigation", choices=["none", "PARA", "PARAWeighted"], default="none")
ap.add_argument("--p", type=float, help="PARA's probability p (needed with --mitigation PARA or PARAWeighted)")
ap.add_argument("--tmro", type=int, default=0, help="maximum row-open time in ns (0 = no limit, the open-row policy)")
ap.add_argument("--force", action="store_true", help="run again even if the result file exists")
a = ap.parse_args()

# ---- the result file name; skip the run if it exists -------------------------------------------------------------
if a.mitigation == "none" and a.p is not None:
    sys.exit("--p needs --mitigation PARA or PARAWeighted")
if a.mitigation != "none" and not (a.p and 0 < a.p < 1):
    sys.exit(f"--mitigation {a.mitigation} needs --p with 0 < p < 1")
if a.refresh == "off" and a.refresh_rate != 1:
    sys.exit("--refresh off and --refresh-rate cannot be combined")
ref = "refoff" if a.refresh == "off" else f"ref{a.refresh_rate}x"
mit = a.mitigation if a.mitigation == "none" else f"{a.mitigation}-p{a.p:g}"
if a.tmro:
    mit += f"-tmro{a.tmro}"
name = f"{a.workload}__{ref}__{mit}"
out = os.path.join(HW, "results", name + ".json")


def plugin_hash():
    with open(PLUGIN, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


if os.path.exists(out) and not a.force:
    old = json.load(open(out)).get("plugin_sha256")
    if a.mitigation != "PARAWeighted" or (os.path.exists(PLUGIN) and old == plugin_hash()):
        print(f"cached: results/{name}.json (already run; use --force to run again)")
        sys.exit(0)
    print(f"your plugin changed since results/{name}.json was made: running again")

# ---- libraries: the given infrastructure always; your plugin only for PARAWeighted -------------------------------
if not os.path.exists(INFRA):
    sys.exit("the HW4 infrastructure library is missing; run once: bash scripts/setup.sh")
ctypes.CDLL(INFRA, mode=os.RTLD_NOW | os.RTLD_GLOBAL)
if a.mitigation == "PARAWeighted":
    if not os.path.exists(PLUGIN):
        sys.exit("PARAWeighted is your Task 4 plugin; build it first: bash scripts/build_plugin.sh")
    ctypes.CDLL(PLUGIN, mode=os.RTLD_NOW | os.RTLD_GLOBAL)
import ramulator as R

# ---- workload ------------------------------------------------------------------------------------------------------
if a.workload == "hammer":
    names, warmup, insts = ["hammer"], 1_000_000, 1_600_000
    if not os.path.exists(os.path.join(HW, "traces", "hammer.trace")):
        import subprocess
        subprocess.run([sys.executable, os.path.join(HW, "scripts", "make_hammer_trace.py"),
                        os.path.join(HW, "traces", "hammer.trace")], check=True)
else:
    mixes = json.load(open(os.path.join(HW, "configs", "mixes.json")))
    if a.workload not in mixes:
        sys.exit(f"unknown workload {a.workload}: use one of {', '.join(mixes)} or hammer")
    names, warmup, insts = mixes[a.workload], 30_000_000, 150_000_000
SLICE_BITS = 31  # each core gets its own 2 GiB slice of the physical address space
traces = []
for k, n in enumerate(names):
    src = os.path.join(HW, "traces", f"{n}.trace")
    if not os.path.exists(src):
        sys.exit(f"missing {src}; run once: bash scripts/setup.sh")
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

fe = R.frontend.SimpleO3(clock_ratio=5, traces=traces, num_expected_insts=insts,
                         translation=R.translation.NoTranslation(max_addr=1 << 34)).to_config()
fe["impl"] = "SimpleO3Warm"
fe["warmup_insts"] = warmup

# ---- memory system -------------------------------------------------------------------------------------------------
org, tim = "DDR4_8Gb_x8", "DDR4_3200AA"
_, t0 = R.dram.DDR4_VRR(org_preset=org, timing_preset=tim, rank=2).resolve()
nREFI, nRFC, nRC, tCK = t0["nREFI"], t0["nRFC"], t0["nRC"], t0["tCK_ps"] / 1000.0
over = {"rank": 2, "nVRR": 2 * nRC}  # one VRR refreshes two rows: it takes 2 x tRC
if a.refresh_rate != 1:
    over["nREFI"] = nREFI // a.refresh_rate
dram = R.dram.DDR4_VRR(org_preset=org, timing_preset=tim, **over)
refresh = R.refresh_manager.NoRefresh() if a.refresh == "off" else {"impl": "AllBankVRR"}

tmp_tag = f"{name}.{os.getpid()}"
cmd_path = os.path.join(HW, "results", f".cmd_{tmp_tag}.csv")
act_path = os.path.join(HW, "results", f".actwin_{tmp_tag}.json")
mit_path = os.path.join(HW, "results", f".mit_{tmp_tag}.json")
os.makedirs(os.path.join(HW, "results"), exist_ok=True)
plugins = [R.controller_plugin.CommandCounter(commands_to_count=["ACT", "RD", "WR", "PREpb", "PREab", "REFab", "VRR"],
                                              path=cmd_path),
           {"impl": "ActWindowCounter", "path": act_path, "window_ns": 64e6, "thresholds": [125, 250, 1000, 4000],
            "blast_radius": 1}]
if a.mitigation == "PARA":
    plugins.append({"impl": "HW4_PARA", "p": a.p})
elif a.mitigation == "PARAWeighted":
    plugins.append({"impl": "HW4_PARAWeighted", "p": a.p, "stats_path": mit_path})
rowpolicy = {"impl": "ClosedTimeout", "t_mro_ns": float(a.tmro)} if a.tmro else R.row_policy.Open()
ctrl = R.controller.GenericDDR(dram=dram, scheduler=R.scheduler.FRFCFS(), row_policy=rowpolicy,
                               addr_mapper=R.addr_mapper.RoBaRaCoCh(), refresh_manager=refresh,
                               controller_plugins=plugins)
mem = R.memory_system.GenericDRAM(clock_ratio=2, controllers=[ctrl],
                                  channel_mapper=R.channel_mapper.CacheLineInterleave())

# ---- run -----------------------------------------------------------------------------------------------------------
print(f"running {name} (warm-up, then {insts / 1e6:g} million measured instructions per core) ...", flush=True)
sim = R.Simulation(fe, mem)
start = time.time()
sim.run()
wall = time.time() - start
st = sim.stats
sim.finalize()
fs, ms = st["frontend"], st["memory_system"]
c = ms["controller"] if isinstance(ms["controller"], dict) else ms["controller"][0]
cores = []
for i, n in enumerate(names):
    cyc = fs[f"end_cycle_core_{i}"] - fs[f"warm_cycle_core_{i}"]
    ins = fs[f"end_insts_core_{i}"] - fs[f"warm_insts_core_{i}"]
    cores.append({"workload": n, "ipc": ins / cyc, "instructions": ins, "cycles": cyc})
cmds = {k: int(v) for k, v in (l.strip().split(", ") for l in open(cmd_path))}
aw = json.load(open(act_path))
res = {
    "config": {"workload": a.workload, "refresh": a.refresh, "refresh_rate": a.refresh_rate,
               "mitigation": a.mitigation, "p": a.p, "tmro_ns": a.tmro,
               "warmup_insts_per_core": warmup, "measured_insts_per_core": insts},
    "cores": cores,
    "measured_ms": round((fs["measure_end_clk"] - fs["measure_start_clk"]) / 4e6, 3),  # cores run at 4 GHz
    "commands": cmds,  # counted in the measured part only
    "row_hits": c.get("row_hits"), "row_misses": c.get("row_misses"), "row_conflicts": c.get("row_conflicts"),
    "timing_ns": {"tCK": tCK, "tRC": nRC * tCK, "tRFC": nRFC * tCK, "tREFI": (nREFI // a.refresh_rate) * tCK},
    "act_counter": {  # per 64 ms window of the measured part; the largest value over all windows
        "windows": len(aw["windows"]),
        "max_acts_one_row": aw["max_acts_any_window"],
        "max_victim_hammer_count": aw["max_victim_hammer_any"],
        "rows_with_at_least": dict(zip([str(t) for t in aw["thresholds"]], aw["max_rows_at_least_any"])),
    },
    "wall_seconds": round(wall, 1),
}
if a.mitigation == "PARAWeighted":
    res["plugin_sha256"] = plugin_hash()
    if os.path.exists(mit_path):
        res["para_weighted"] = json.load(open(mit_path))
for p in (cmd_path, act_path, mit_path):
    if os.path.exists(p):
        os.remove(p)
json.dump(res, open(out + ".part", "w"), indent=1)
os.replace(out + ".part", out)
for i, cr in enumerate(cores):
    print(f"core {i} {cr['workload']:10} IPC {cr['ipc']:.3f}")
print(f"ACT {cmds.get('ACT', 0)}  VRR {cmds.get('VRR', 0)}  REFab {cmds.get('REFab', 0)}  "
      f"largest victim hammer count {res['act_counter']['max_victim_hammer_count']}")
print(f"saved results/{name}.json  ({wall:.0f} s)")
