#!/usr/bin/env python3
"""Multiprogram metrics from run_sim.py result files.

  python3 scripts/metrics.py results/P__FCFS__RoBaRaCoCh__open__ch1.json  alone_ipc.json

alone_ipc.json maps workload name -> IPC when it runs alone (task 3.2: python3 scripts/collect_alone.py makes it from your Q1.2 runs), e.g. {"libquantum": 1.31, ...}.
Task 3.2: fill in the five formulas below (the handout defines them). Nothing else in this file needs to change.
"""
import json, sys


def ntt(ipc_alone, ipc_shared):
    """Normalized turnaround time of one program."""
    raise NotImplementedError("TODO task 3.2")


def antt(ntts):
    raise NotImplementedError("TODO task 3.2")


def stp(ntts):
    raise NotImplementedError("TODO task 3.2")


def max_slowdown(ntts):
    raise NotImplementedError("TODO task 3.2")


def unfairness(ntts):
    raise NotImplementedError("TODO task 3.2")


if __name__ == "__main__":
    res = json.load(open(sys.argv[1]))
    alone = json.load(open(sys.argv[2]))
    n = [ntt(alone[c["workload"]], c["ipc"]) for c in res["cores"]]
    print("NTT per core:", " ".join(f"{x:.2f}" for x in n))
    print(f"ANTT {antt(n):.2f}  STP {stp(n):.2f}  max slowdown {max_slowdown(n):.2f}  unfairness {unfairness(n):.2f}")
