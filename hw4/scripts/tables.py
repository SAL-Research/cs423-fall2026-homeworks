#!/usr/bin/env python3
"""Print the tables of every task (Markdown) from the result files in results/.

    python3 scripts/tables.py            # all tasks
    python3 scripts/tables.py 3          # only Task 3

A table row appears only if its result file exists. The slowdown of a run against a reference run is
    slowdown = 1 - (1/4) * sum over the 4 cores of (IPC of the core in the run / IPC of the same core in the reference)
(for the 1-core hammer trace, the sum has one term).
"""
import glob, json, os, re, sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")


def load(name):
    p = os.path.join(R, name + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


def slowdown(run, ref):
    return 1 - sum(c["ipc"] / r["ipc"] for c, r in zip(run["cores"], ref["cores"])) / len(run["cores"])


def pct(x):
    return f"{round(100 * x, 1) + 0.0:.1f}"  # + 0.0 turns -0.0 into 0.0


def row(*cells):
    print("| " + " | ".join(str(c) for c in cells) + " |")


def header(*cells):
    row(*cells)
    row(*["---"] * len(cells))


def runs(prefix):
    """All result files whose name starts with prefix, sorted by p and then by tmro."""
    out = []
    for p in glob.glob(os.path.join(R, prefix + "*.json")):
        r = json.load(open(p))
        out.append((r["config"]["p"] or 0, r["config"]["tmro_ns"], os.path.basename(p)[:-5], r))
    return sorted(out, key=lambda t: (t[0], t[1]))


def task1():
    print("## Task 1: the cost of refresh (mix Y)\n")
    off = load("Y__refoff__none")
    header("run", "tREFI (ns)", "tRFC (ns)", "IPC per core", "slowdown per core (%)", "slowdown vs refresh off (%)",
           "file")
    for name, label in (("Y__refoff__none", "refresh off"), ("Y__ref1x__none", "refresh 1x"),
                        ("Y__ref2x__none", "refresh 2x"), ("Y__ref4x__none", "refresh 4x")):
        r = load(name)
        if not r:
            continue
        t = r["timing_ns"]
        row(label, "-" if r["config"]["refresh"] == "off" else f"{t['tREFI']:.0f}", "-" if r["config"]["refresh"] == "off" else f"{t['tRFC']:.0f}",
            " ".join(f"{c['ipc']:.3f}" for c in r["cores"]),
            " ".join(pct(1 - c["ipc"] / o["ipc"]) for c, o in zip(r["cores"], off["cores"])) if off else "-",
            pct(slowdown(r, off)) if off else "(run refresh off)", name)
    print()


def task2():
    print("## Task 2: the activation budget (no mitigation)\n")
    header("run", "measured ms", "ACTs", "largest ACTs of one row", "largest victim hammer count",
           "rows (of all banks) with >= 125 / 250 / 1000 / 4000 ACTs", "file")
    for name in ("Y__ref1x__none", "hammer__ref1x__none"):
        r = load(name)
        if not r:
            continue
        a = r["act_counter"]
        row(r["config"]["workload"], r["measured_ms"], r["commands"]["ACT"], a["max_acts_one_row"],
            a["max_victim_hammer_count"], " / ".join(str(v) for v in a["rows_with_at_least"].values()), name)
    print("\nThe counter values are the largest over the 64 ms windows of the measured part.\n")


def job_ps(job, workload):
    """The values of p in a job file's PARA lines (without --tmro) for one workload."""
    ps = set()
    path = os.path.join(R, "..", "jobs", job)
    for line in open(path) if os.path.exists(path) else []:
        m = re.search(r"--workload\s+(\S+).*--mitigation\s+PARA\s+--p\s+([0-9.eE-]+)\s*$", line.split("#")[0])
        if m and m.group(1) == workload:
            ps.add(float(m.group(2)))
    return ps


def task3():
    print("## Task 3: PARA as N_RH falls (no row-open-time limit)\n")
    for wl, ref_name in (("Y", "Y__ref1x__none"), ("hammer", "hammer__ref1x__none")):
        ref = load(ref_name)
        header("workload", "p", "slowdown vs no mitigation (%)", "VRRs", "VRRs per 1000 ACTs",
               "largest victim hammer count", "file")
        if ref:
            row(wl, "none", "0.0", 0, 0, ref["act_counter"]["max_victim_hammer_count"], ref_name)
        mine = job_ps("task3.txt", wl)  # only this task's runs (not, e.g., Task 4's plain PARA)
        for p, tmro, name, r in runs(f"{wl}__ref1x__PARA-p"):
            if tmro or (mine and p not in mine):
                continue
            c = r["commands"]
            row(wl, p, pct(slowdown(r, ref)) if ref else "(run the baseline)", c["VRR"],
                f"{1000 * c['VRR'] / c['ACT']:.1f}", r["act_counter"]["max_victim_hammer_count"], name)
        print()


def task4():
    print("## Task 4: RowPress-aware PARA (mix Y, N_RH = 500)\n")
    ref = load("Y__ref1x__PARA-p0.067")
    header("run", "slowdown vs PARA p = 0.067 (%)", "VRRs", "ACTs", "row hits / misses / conflicts (%)",
           "mean weight",
           "closings with weight 1 / 2-3 / 4-7 / 8-15 / 16+", "file")
    rows = [r for r in runs("Y__ref1x__PARA") if r[0] in (0.067, 0.092, 0.16)]
    rows.sort(key=lambda r: (r[3]["config"]["mitigation"] == "PARAWeighted", r[1]))  # PARA, (A) by t_mro, then (B)
    for p, tmro, name, r in rows:
        c = r["commands"]
        n = r["row_hits"] + r["row_misses"] + r["row_conflicts"]
        w = r.get("para_weighted")
        label = r["config"]["mitigation"] + (f", t_mro {tmro} ns" if tmro else "") + f", p {p}"
        row(label, pct(slowdown(r, ref)) if ref else "(run PARA p 0.067)", c["VRR"], c["ACT"],
            " / ".join(f"{100 * r[k] / n:.1f}" for k in ("row_hits", "row_misses", "row_conflicts")),
            f"{w['mean_weight']:.2f}" if w else "-",
            " / ".join(str(v) for v in w["weight_histogram"].values()) if w else "-", name)
    print()


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2", "3", "4"]
    for t in which:
        {"1": task1, "2": task2, "3": task3, "4": task4}[t]()
