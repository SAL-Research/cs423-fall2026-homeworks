#!/usr/bin/env python3
"""Download the four public workload traces of mix Y at a pinned version, check them, and prepare them.

Run once inside the course container, from the hw4/ directory (needs the network the first time). scripts/setup.sh
calls it for you:
    python3 scripts/get_traces.py
Result: traces/<name>.trace for leslie3d, xalancbmk, omnetpp and lbm (the whole public trace, about 200 million
instructions each), ready for Ramulator. A few malformed lines are dropped and counted. The downloads (about 75 MB)
are cached in traces/download/; delete that folder afterwards to save disk space.

Source (public, fetched from the upstream repository; nothing is redistributed by the course):
  Ramulator 1 CPU traces (SPEC CPU2006-derived): github.com/CMU-SAFARI/ramulator @214f635, cputraces/
"""
import gzip, hashlib, io, json, os, sys, tarfile, urllib.request

R1 = "https://raw.githubusercontent.com/CMU-SAFARI/ramulator/214f635/cputraces/{}.gz"
WORKLOADS = {  # name: (url, member-in-tar or None)
    "leslie3d": (R1.format("437.leslie3d"), None), "xalancbmk": (R1.format("483.xalancbmk"), None),
    "omnetpp": (R1.format("471.omnetpp"), None), "lbm": (R1.format("470.lbm"), None),
}
INSTS = 200_000_000  # keep the whole public trace (about 200 million instructions)
HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "..", "configs", "traces.sha256.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def download(url, dst):
    if os.path.exists(dst):
        return
    print(f"  downloading {url}", flush=True)
    tmp = dst + ".part"
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as o:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            o.write(b)
    os.replace(tmp, dst)


def lines(path, member):
    if member is None:
        return gzip.open(path, "rt", newline="")
    t = tarfile.open(path, "r:gz")
    for m in t.getmembers():
        if m.isfile() and os.path.basename(m.name).startswith(member) and not os.path.basename(m.name).startswith("._"):
            return io.TextIOWrapper(t.extractfile(m), newline="")
    raise SystemExit(f"no trace file '{member}*' inside {path}")


def prepare(src, member, dst):
    """Keep '<non-memory instructions> <load address> [<writeback address>]' lines with decimal, non-negative
    numbers; stop once the trace holds INSTS instructions (each line = its non-memory instructions + 1 load)."""
    insts = kept = dropped = 0
    with lines(src, member) as f, open(dst + ".part", "w", newline="\n") as o:
        for raw in f:
            tok = raw.split()
            if len(tok) not in (2, 3) or not all(t.isdigit() for t in tok):
                dropped += 1
                continue
            o.write(" ".join(tok) + "\n")
            kept += 1
            insts += int(tok[0]) + 1
            if insts >= INSTS:
                break
    os.replace(dst + ".part", dst)
    return insts, kept, dropped


def main():
    names = sys.argv[1:] or list(WORKLOADS)
    record = "--record" in names
    names = [n for n in names if n != "--record"] or list(WORKLOADS)
    os.makedirs("traces/download", exist_ok=True)
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    for n in names:
        if n not in WORKLOADS:
            raise SystemExit(f"unknown workload {n}; choose from {', '.join(WORKLOADS)}")
        url, member = WORKLOADS[n]
        dl = os.path.join("traces/download", os.path.basename(url))
        out = f"traces/{n}.trace"
        print(f"[{n}]", flush=True)
        download(url, dl)
        h = sha256(dl)
        if record:
            man[os.path.basename(url)] = h
        elif man.get(os.path.basename(url)) not in (None, h):
            os.remove(dl)
            raise SystemExit(f"checksum mismatch for {dl}; deleted it, please run the script again")
        if os.path.exists(out):
            print("  already prepared")
            continue
        insts, kept, dropped = prepare(dl, member, out)
        print(f"  {out}: {insts:,} instructions, {kept:,} memory accesses, {dropped} malformed lines dropped")
    if record:
        json.dump(man, open(MANIFEST, "w"), indent=1, sort_keys=True)
    print("done")


if __name__ == "__main__":
    main()
