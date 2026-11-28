#!/usr/bin/env python3
"""Collect the alone IPC of every workload into alone_ipc.json (input of scripts/metrics.py).

  python3 scripts/collect_alone.py            # reads results/*.json, writes alone_ipc.json

A result counts as "alone" when it has one core, the default system (scheduler FRFCFS-Textbook, mapper RoBaRaCoCh,
open row policy, one channel) and the default 10 million instructions. Workloads without such a result are
listed as missing; run them with:  python3 scripts/run_sim.py --workloads <name>
"""
import glob, json, os

HW = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
alone = {}
for f in sorted(glob.glob(os.path.join(HW, "results", "*.json"))):
    r = json.load(open(f))
    if (len(r["cores"]) == 1 and r["scheduler"] == "FRFCFS-Textbook" and r["mapper"] == "RoBaRaCoCh"
            and r["rowpolicy"] == "open" and r["channels"] == 1 and r["insts_per_core"] == 10_000_000
            and not r["params"]):
        alone[r["workloads"][0]] = r["cores"][0]["ipc"]
json.dump(alone, open(os.path.join(HW, "alone_ipc.json"), "w"), indent=1, sort_keys=True)
print(f"alone_ipc.json: {len(alone)} workloads")
mixes = json.load(open(os.path.join(HW, "configs", "mixes.json")))
missing = sorted({w for m in mixes.values() for w in m} - set(alone))
if missing:
    print("missing alone results for the mix workloads:", ", ".join(missing))
