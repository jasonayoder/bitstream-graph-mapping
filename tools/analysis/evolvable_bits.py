#!/usr/bin/env python3
"""Which configuration bits can a genome change at all? Exhaustive per-field enumeration for one mode (WORKLOG item 16).

    python tools/analysis/evolvable_bits.py                      # twoin fabric8, pin gene, clocked and clockless
    python tools/analysis/evolvable_bits.py --json out.json      # also write the bit list

Why: the client verifier (rule S4: no design may drive FPGA pins 26 or 35) decodes every bitstream with IceStorm and
costs 2.9 s per circuit (timing/README.md). If the set of bits that ANY genome of a mode can change contains no
IO pin-configuration bit, every genome of that mode is safe by construction, and the per-bitstream check can shrink to
"differs from the S4-verified template only inside this set" (microseconds).

How: a mode writes each node's settings into fixed places of a template; which bits change depends on that node's
input pair (A, B) together (the router assigns tracks per pair), its truth table and its register flag, and on the pin
gene. So the tool compiles, for every node, every input pair, every single truth-table bit and the register (others
left at the base genome), and every one of the 256 pin-gene values, in both clocked and clockless variants, and
collects every (tile, row, column) whose value differs from the base genome's configuration. Each bit is then named
with IceStorm's tile database (routing, buffer, LUT, ... or an IO cell's pin configuration). No hardware is used.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import json
import re
import sys
import time


def tile_maps(ic):
    """(kind, x, y) -> the tile's bit rows, for every tile type the configuration has."""
    out = {}
    for kind, d in (
        ("logic", ic.logic_tiles),
        ("io", ic.io_tiles),
        ("ramb", ic.ramb_tiles),
        ("ramt", ic.ramt_tiles),
        ("ipcon", ic.ipcon_tiles),
    ):
        for k, v in d.items():
            out[(kind, *k)] = v
    for i, d in enumerate(ic.dsp_tiles):
        for k, v in d.items():
            out[(f"dsp{i}", *k)] = v
    return out


def diff(base, other):
    """Every (kind, x, y, row, col) whose bit differs between two configurations."""
    out = set()
    for key, rows in tile_maps(other).items():
        b = base[key]
        for r, (ra, rb) in enumerate(zip(rows, b)):
            if ra != rb:
                out.update((*key, r, c) for c, (x, y) in enumerate(zip(ra, rb)) if x != y)
    return out


def names(ic, bits):
    """IceStorm's names for each changed bit: {(kind, x, y, r, c): {'routing ...', 'buffer ...', ...}}."""
    by_tile = collections.defaultdict(set)
    for kind, x, y, r, c in bits:
        by_tile[(kind, x, y)].add((r, c))
    out = {}
    for (kind, x, y), rc in by_tile.items():
        for entry in ic.tile_db(x, y):
            for bit in entry[0]:
                m = re.match(r"!?B(\d+)\[(\d+)\]", bit)
                pos = (int(m.group(1)), int(m.group(2)))
                if pos in rc:
                    out.setdefault((kind, x, y, *pos), set()).add(" ".join(map(str, entry[1:])))
    return out


def main() -> int:
    """Enumerate, classify, report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", help="write the evolvable bits and their names here")
    a = ap.parse_args()
    from bgm.modes.base import get_mode

    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    tpl = m.template()
    zero_nodes = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for v in range(m.H) for u in range(m.W)}
    ncodes = 2**m.ibits
    t0 = time.time()
    union, n_compiles = set(), 0
    for clocked in (True, False):
        base_g = m.encode_nodes(zero_nodes, [0] * 8)
        base = tile_maps(m.compile(tpl, base_g, clocked=clocked)[0])

        def add(g, base=base, clocked=clocked):
            """Compile one genome and add the bits it changes from the base to the union."""
            nonlocal n_compiles
            union.update(diff(base, m.compile(tpl, g, clocked=clocked)[0]))
            n_compiles += 1

        for node in zero_nodes:
            for av, bv in itertools.product(range(ncodes), range(ncodes)):  # every input pair
                nodes = {k: dict(v) for k, v in zero_nodes.items()}
                nodes[node].update(A=av, B=bv)
                add(m.encode_nodes(nodes, [0] * 8))
            for bit in range(4):  # every truth-table bit
                nodes = {k: dict(v) for k, v in zero_nodes.items()}
                nodes[node]["f"] = 1 << bit
                add(m.encode_nodes(nodes, [0] * 8))
            nodes = {k: dict(v) for k, v in zero_nodes.items()}
            nodes[node]["reg"] = 1
            add(m.encode_nodes(nodes, [0] * 8))
        for pg in range(256):  # every pin-gene value
            add(m.encode_nodes(zero_nodes, [(pg >> (7 - i)) & 1 for i in range(8)]))
    ic = m.compile(tpl, m.encode_nodes(zero_nodes, [0] * 8), clocked=True)[0]
    named = names(ic, union)
    kinds = collections.Counter(k[0] for k in union)
    first = collections.Counter()
    for v in named.values():
        for n in {s.split()[0] for s in v}:
            first[n] += 1
    io_bits = {k: sorted(v) for k, v in named.items() if k[0] == "io"}
    io_kinds = collections.Counter(s.split()[0] for v in io_bits.values() for s in v)
    pin_cfg = {k: v for k, v in io_bits.items() if any(not s.startswith(("buffer", "routing")) for s in v)}
    unnamed = [k for k in union if k not in named]
    print(f"{n_compiles} compiles in {time.time() - t0:.0f} s; evolvable bits: {len(union)}")
    print("by tile type:", dict(kinds))
    print("by IceStorm function:", dict(first))
    print(f"IO-tile bits: {len(io_bits)} in tiles {sorted({k[1:3] for k in io_bits})}; functions {dict(io_kinds)}")
    print(f"IO bits that are NOT routing/buffer (pin configuration etc.): {len(pin_cfg)}")
    for k, v in list(pin_cfg.items())[:10]:
        print("   ", k, v)
    print(f"bits with no IceStorm name: {len(unnamed)}")
    if a.json:
        json.dump(
            {
                "mode": "twoin fabric8 pin_gene",
                "bits": [list(k) for k in sorted(union)],
                "names": {"|".join(map(str, k)): sorted(v) for k, v in named.items()},
            },
            open(a.json, "w"),
            indent=1,
        )
    return 1 if pin_cfg else 0


if __name__ == "__main__":
    sys.exit(main())
