#!/usr/bin/env python3
"""Task 3 figure: the slowdown of mix Y under PARA as the read disturbance threshold N_RH falls.

Run inside the container, from hw4/:
    python3 scripts/plot_task3.py
It reads your values of p from jobs/task3.txt (the four mix-Y PARA lines, in the order N_RH = 4000, 1000, 250, 125),
reads the matching result files in results/, and writes report/fig_task3_slowdown.pdf (for LaTeX) and
report/fig_task3_slowdown.png (for Word, Google Docs or Markdown). Insert one of them into your report.

The slowdown is the one in tables.py: against mix Y without a mitigation (results/Y__ref1x__none.json).
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")  # no display in the container
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tables import load, slowdown  # same files, same formula as the tables

HW = os.path.join(HERE, "..")
THRESHOLDS = [4000, 1000, 250, 125]  # the order of the PARA lines in jobs/task3.txt


def p_values():
    """The p of each mix-Y PARA line of jobs/task3.txt, in file order."""
    ps = []
    for line in open(os.path.join(HW, "jobs", "task3.txt")):
        line = line.split("#")[0]
        m = re.search(r"--workload\s+Y\b.*--mitigation\s+PARA\s+--p\s+(\S+)", line)
        if m and "--tmro" not in line:
            ps.append(m.group(1))
    if len(ps) != 4 or any(p.startswith("P_") for p in ps):
        sys.exit("jobs/task3.txt: write your four values of p (Q3.1) in place of P_4000 ... P_125 first")
    return [float(p) for p in ps]


def main():
    ref = load("Y__ref1x__none")
    if ref is None:
        sys.exit("missing results/Y__ref1x__none.json: run bash scripts/run_jobs.sh jobs/task3.txt first")
    points = []
    for n_rh, p in zip(THRESHOLDS, p_values()):
        run = load(f"Y__ref1x__PARA-p{p:g}")
        if run is None:
            sys.exit(f"missing results/Y__ref1x__PARA-p{p:g}.json: run bash scripts/run_jobs.sh jobs/task3.txt first")
        points.append((n_rh, p, 100 * slowdown(run, ref)))

    plt.rcParams.update({"font.size": 13, "axes.labelsize": 13, "pdf.fonttype": 42, "ps.fonttype": 42})
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    x = [n for n, _, _ in points]  # log scale: equal distances mean equal ratios (4000 -> 1000 -> 250 is 4x, 4x)
    y = [s for _, _, s in points]
    ax.plot(x, y, color="black", marker="o", markersize=8, linewidth=2)
    for xi, yi in zip(x, y):  # the value of each point, above and to the left (the curve rises to the right)
        ax.annotate(f"{yi:.1f}%", (xi, yi), textcoords="offset points", xytext=(-6, 6), ha="right", fontsize=12)
    ax.set_xscale("log")
    ax.set_xlim(max(x) * 1.6, min(x) / 1.6)  # inverted: N_RH decreases to the right (more vulnerable chips)
    ax.set_xticks(x)
    # Each tick names the threshold and, in parentheses, the p that PARA uses for it.
    ax.set_xticklabels([f"{n:,}\n(p={p:g})" for n, p, _ in points], fontsize=11)
    ax.minorticks_off()
    ax.set_xlabel(r"Read disturbance threshold $N_{RH}$ (PARA probability $p$), log scale")
    ax.set_ylabel("Slowdown of mix Y (%)")
    ax.set_ylim(0, max(y) * 1.2)
    ax.grid(axis="y", linestyle=":", linewidth=0.8, color="0.6")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()

    out = os.path.join(HW, "report", "fig_task3_slowdown")
    fig.savefig(out + ".pdf")
    fig.savefig(out + ".png", dpi=300)
    print(f"wrote report/fig_task3_slowdown.pdf and .png")
    print("Suggested caption: Slowdown of mix Y with PARA against mix Y without a mitigation, as the read "
          "disturbance threshold N_RH decreases (left to right). In parentheses: the PARA probability p.")


if __name__ == "__main__":
    main()
