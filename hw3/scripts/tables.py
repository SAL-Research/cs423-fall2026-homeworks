#!/usr/bin/env python3
"""Print the tables of your report from the result files in results/ (Markdown tables, ready to paste).

  python3 scripts/tables.py                   # every table it can build from results/
  python3 scripts/tables.py P__ PARBS         # only result files whose name contains every given word

Three tables:
  1. one-core runs on the default system: IPC, MPKI, row-hit rate (task 1.2);
  2. one-core runs on other systems (row policy, mapper, channels, parameters), next to the default (tasks 1.3, 2);
  3. four-core mixes: NTT per core, ANTT, STP, maximum slowdown, unfairness. This table uses YOUR formulas in
     scripts/metrics.py (task 3.2) and the alone IPCs in alone_ipc.json (python3 scripts/collect_alone.py).
     Until metrics.py is filled in, it prints the IPC per core instead.
The numbers are rounded for reading; the result files hold the exact values.
"""
import glob, json, os, sys

HW = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(HW, "scripts"))
import metrics  # noqa: E402  (your task 3.2 code)

DEFAULT = {"scheduler": "FRFCFS-Textbook", "mapper": "RoBaRaCoCh", "rowpolicy": "open", "channels": 1}


def label(r, scheduler=False):
    """What differs from the default system, for example 'BlockInterleave' or 'closed' or 'PARBS marking_cap=2'.
    With scheduler=True the scheduler name is always shown (mix tables)."""
    parts = [str(r[k]) if k != "channels" else f"{r[k]} channels"
             for k in ("scheduler", "mapper", "rowpolicy", "channels") if r[k] != DEFAULT[k] or (scheduler and k == "scheduler")]
    parts += [f"{k}={v}" for k, v in sorted(r["params"].items())]
    return " ".join(parts) or "default"


ORDER = ["FCFS", "FRFCFS-Textbook", "PARBS", "closed", "BlockInterleave", "ChRaBaRoCo", "MOP4CLXOR", "2 channels"]


def order_key(text):
    """Sort labels in the handout's order; parameters by their numeric value (cap 2 before cap 10)."""
    words = text.split()
    key = []
    for w in words:
        name, _, value = w.partition("=")
        rank = ORDER.index(name) if name in ORDER else len(ORDER)
        key.append((rank, name, int(value) if value.lstrip("-").isdigit() else 0))
    return key


def hit_rate(c):
    return c["read_row_hits"] / c["dram_reads"] if c["dram_reads"] else 0.0


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "|".join("---" for _ in header) + "|")
    for row in rows:
        print("| " + " | ".join(row) + " |")
    print()


words = sys.argv[1:]
files = [f for f in sorted(glob.glob(os.path.join(HW, "results", "*.json")))
         if all(w in os.path.basename(f) for w in words)]
if not files:
    sys.exit("no result files match" + (": " + " ".join(words) if words else " (results/ is empty)"))
res = [(os.path.basename(f), json.load(open(f))) for f in files]
alone_runs = [(n, r) for n, r in res if len(r["cores"]) == 1]
mix_runs = [(n, r) for n, r in res if len(r["cores"]) > 1]

# 1. one-core runs, default system
default = {r["workloads"][0]: r["cores"][0] for _, r in alone_runs if label(r) == "default"}
if default:
    print("## One-core runs, default system (FRFCFS-Textbook, RoBaRaCoCh, open rows, 1 channel)\n")
    table(["workload", "IPC", "MPKI", "row-hit rate"],
          [[w, f"{c['ipc']:.2f}", f"{1000 * c['dram_reads'] / 10_000_000:.1f}", f"{100 * hit_rate(c):.1f}%"]
           for w, c in sorted(default.items(), key=lambda x: -x[1]["dram_reads"])])

# 2. one-core runs, other systems
other = {}
for _, r in alone_runs:
    if label(r) != "default":
        other.setdefault(r["workloads"][0], {})[label(r)] = r["cores"][0]
if other:
    configs = sorted({cfg for d in other.values() for cfg in d}, key=order_key)
    print("## One-core runs, other systems (IPC / row-hit rate; 'default' is the system of the table above)\n")
    cell = lambda c: f"{c['ipc']:.2f} / {100 * hit_rate(c):.1f}%" if c else "-"
    table(["workload", "default"] + configs,
          [[w, cell(default.get(w))] + [cell(d.get(cfg)) for cfg in configs] for w, d in sorted(other.items())])

# 3. mixes
if mix_runs:
    alone_file = os.path.join(HW, "alone_ipc.json")
    alone = json.load(open(alone_file)) if os.path.exists(alone_file) else {}
    print("## Four-core mixes\n")
    known = list(json.load(open(os.path.join(HW, "configs", "mixes.json"))))
    names = {r["mix"] or "+".join(r["workloads"]) for _, r in mix_runs}
    for mix in sorted(names, key=lambda m: (known.index(m) if m in known else len(known), m)):
        runs = [r for _, r in mix_runs if (r["mix"] or "+".join(r["workloads"])) == mix]
        wl = runs[0]["workloads"]
        print(f"Mix {mix}: " + ", ".join(f"core {i} {w}" for i, w in enumerate(wl)) + "\n")
        rows, done = [], True
        for r in sorted(runs, key=lambda r: order_key(label(r, True))):
            try:
                n = [metrics.ntt(alone[c["workload"]], c["ipc"]) for c in r["cores"]]
                rows.append([label(r, True)] + [f"{x:.2f}" for x in n] +
                            [f"{metrics.antt(n):.2f}", f"{metrics.stp(n):.2f}",
                             f"{metrics.max_slowdown(n):.2f}", f"{metrics.unfairness(n):.2f}"])
            except (NotImplementedError, KeyError, TypeError):
                done = False
                rows.append([label(r, True)] + [f"{c['ipc']:.2f}" for c in r["cores"]] + ["-"] * 4)
        table(["scheduler and system"] + [f"core {i}" for i in range(len(wl))] + ["ANTT", "STP", "max slowdown", "unfairness"],
              rows)
        if not done:
            print("(Some rows show IPC per core, not NTT: scripts/metrics.py is not filled in yet (task 3.2), or "
                  "alone_ipc.json is missing a workload: run python3 scripts/collect_alone.py.)\n")
