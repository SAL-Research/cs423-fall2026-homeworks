#!/usr/bin/env python3
"""Write a RowHammer access trace for the HW4 system (pure address arithmetic, deterministic, no random numbers).

  python3 scripts/make_hammer_trace.py traces/hammer.trace --victim 1000 --sides 2 --lines 3000000

Address layout of the HW4 system (RoBaRaCoCh, 1 channel, DDR4 8 Gb x8, 2 ranks): from the least significant bit:
  6 bits byte-in-line | 7 bits column | 1 bit rank | 4 bits bank (2 bank group + 2 bank) | 16 bits row.
So the row number starts at bit 18 (ROW_SHIFT). Every access targets the same bank, in a different row from the
previous access, so every access is a row conflict and issues an ACT. The shared last-level cache has 4096 sets of 8 ways
(2 MB, 64 B lines), and the set index is address bits 6..17: all rows below map to ONE set, so a loop over at least 9 such
lines never hits in the cache (it evicts itself). The loop holds `--sides` aggressor rows around the victim
(double-sided: victim-1 and victim+1; many-sided: victim-1, victim+1, victim+3, ... spaced by 2) and enough decoy rows far
from the victim (row 20000 + 2*i, never adjacent to anything else) to reach 10 lines per round.
Trace line: "<non-memory instructions before the access> <address>" (here 0).
"""
import argparse
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--victim", type=int, default=1000)
ap.add_argument("--sides", type=int, default=2); ap.add_argument("--lines", type=int, default=3_000_000)
ap.add_argument("--bank", type=int, default=0); ap.add_argument("--rank", type=int, default=0)
ap.add_argument("--round", type=int, default=10, help="distinct lines per loop round (>= 9 to defeat the 8-way cache set)")
a = ap.parse_args()
ROW_SHIFT, BANK_SHIFT, RANK_SHIFT = 18, 14, 13
aggr = [a.victim - 1 + 2 * i for i in range(a.sides)]
decoy = [20000 + 2 * i for i in range(max(0, a.round - a.sides))]
rows = aggr + decoy
addr = [(r << ROW_SHIFT) | (a.bank << BANK_SHIFT) | (a.rank << RANK_SHIFT) for r in rows]
with open(a.out, "w") as f:
    for i in range(a.lines):
        f.write(f"0 {addr[i % len(addr)]}\n")
print(f"aggressor rows {aggr}, decoy rows {decoy[:3]}..., {a.lines} lines")
