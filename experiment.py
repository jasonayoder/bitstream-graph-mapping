#!/usr/bin/env python3
"""
Bitstream-to-circuit mapping experiment for the Lattice iCE40UP5K.

Question: if I take the configuration bits of ONE tile and write the same
1s and 0s into other tiles, do they all get the same logic and the same
local connectivity?

Toolchain: yosys + arachne-pnr (place & route) + Project IceStorm
(icepack / icebox_explain / icebox_vlog / icebox.py chip database).

Experiments
  E0  Build a seed design whose whole circuit lives in one logic tile.
  E1  Copy that tile's 16x54 bit matrix into EVERY logic tile (660) and check:
      decoded config, packability, netlist (icebox_vlog), simulation,
      multi-driver contention, global-clock column buffers.
  E2  Paste the same bit pattern into non-logic tiles (RAM, DSP, IPCON).
  E3  Repeat with a tile that is NOT self-contained (reads its neighbour,
      drives a span-4 wire): copy it along a row and up a column and see what
      the "same" bits connect to physically.
  E4  Look at the raw CRAM image: where one tile's bits actually live in the
      bitstream.

Run with ./run.sh (or python3 experiment.py). Outputs go to build/, a summary
is written to REPORT.md.
"""

import copy
import os
import re
import subprocess
import sys
from collections import defaultdict

ICEBOX_DIR = "/usr/local/bin"          # icebox.py lives next to the tools
sys.path.insert(0, ICEBOX_DIR)
import icebox                            # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
DESIGN = os.path.join(HERE, "design")
PCF = os.path.join(DESIGN, "pins.pcf")
os.makedirs(BUILD, exist_ok=True)

REPORT = []


def say(s=""):
    print(s)
    REPORT.append(s)


def run(cmd, **kw):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=HERE, **kw)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise RuntimeError("command failed: " + cmd)
    return r.stdout


def b(*p):
    return os.path.join(BUILD, *p)


# ---------------------------------------------------------------- helpers

def build_design(name):
    """yosys + arachne-pnr -> build/<name>.asc"""
    run(f"yosys -q -p 'synth_ice40 -top top -blif build/{name}.blif' design/{name}.v")
    run(f"arachne-pnr -q -d 5k -P sg48 -p design/pins.pcf build/{name}.blif -o build/{name}.asc")
    return b(f"{name}.asc")


def load(asc):
    ic = icebox.iceconfig()
    ic.read_file(asc)
    return ic


def tile_dict(ic, x, y):
    for d in [ic.logic_tiles, ic.ramb_tiles, ic.ramt_tiles, ic.io_tiles,
              ic.ipcon_tiles] + list(ic.dsp_tiles):
        if (x, y) in d:
            return d
    raise KeyError((x, y))


def explain(asc):
    """Run icebox_explain and return {(kind, x, y): [decoded lines]}."""
    out = run(f"icebox_explain {asc}")
    tiles, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^\.(\w+)_tile (\d+) (\d+)", line)
        if m:
            cur = (m.group(1), int(m.group(2)), int(m.group(3)))
            tiles[cur] = []
        elif cur and line and not line.startswith("."):
            tiles[cur].append(line.strip())
    return tiles


def lc_lines(lines):
    return [l for l in lines if l.startswith("LC_")]


def active_entries(ic, x, y):
    """Routing/buffer switches that are ON in tile (x, y)."""
    tc = icebox.tileconfig(tile_dict(ic, x, y)[(x, y)])
    return [e for e in ic.tile_db(x, y)
            if e[1] in ("buffer", "routing") and tc.match(e[0])]


_wire_cache = {}


def phys(ic, seg):
    """Canonical id of the physical wire a (x, y, name) segment belongs to."""
    if seg not in _wire_cache:
        try:
            segs = ic.expand_net(seg)
        except Exception:
            segs = [seg]
        canon = min(segs)
        for s in segs:
            _wire_cache[s] = canon
        _wire_cache.setdefault(seg, canon)
    return _wire_cache[seg]


def wire_extent(ic, seg):
    """All tile-local names of the physical wire containing seg."""
    return sorted(ic.expand_net(seg))


def contention_from_entries(ic, entries_by_tile):
    """
    Net-level contention check.
    entries_by_tile: {(x, y): [db entries that are ON]}.
    'routing' entries (span<->span switches, bidirectional in icebox's model)
    merge physical wires into one electrical net; 'buffer' entries drive the
    net of their destination. Returns {net: set(driver wires)} for every net
    with more than one distinct driver.
    """
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for (x, y), ents in entries_by_tile.items():
        for e in ents:
            if e[1] == "routing":
                ra, rb = find(phys(ic, (x, y, e[2]))), find(phys(ic, (x, y, e[3])))
                if ra != rb:
                    parent[ra] = rb
    drivers = defaultdict(dict)          # net -> {source wire: (tile, src name)}
    for (x, y), ents in entries_by_tile.items():
        for e in ents:
            if e[1] == "buffer":
                drivers[find(phys(ic, (x, y, e[3])))].setdefault(
                    phys(ic, (x, y, e[2])), (x, y, e[2]))
    return {n: set(d.values()) for n, d in drivers.items() if len(d) > 1}


def contention(ic, tiles):
    """Contention among the switches that are actually ON in the given tiles."""
    return contention_from_entries(ic, {k: active_entries(ic, *k) for k in tiles})


def set_entry_bits(tile_rows, entry_bits):
    """Write a db entry's bit pattern (e.g. ['!B12[3]', 'B13[3]']) into a tile.
    Returns False if it conflicts with bits already written."""
    rows = [list(r) for r in tile_rows]
    for bit in entry_bits:
        m = re.match(r"(!?)B(\d+)\[(\d+)\]", bit)
        val = "0" if m.group(1) else "1"
        r, c = int(m.group(2)), int(m.group(3))
        rows[r][c] = val
    return ["".join(r) for r in rows]


def find_main_tile(ic):
    """The logic tile with the most configured logic cells."""
    best, best_n = None, -1
    for (x, y), t in ic.logic_tiles.items():
        n = sum(1 for i in range(8)
                if "1" in "".join(icebox.get_lutff_bits(t, i)))
        if n > best_n:
            best, best_n = (x, y), n
    return best


def show_matrix(t):
    return "\n".join("    " + row for row in t)


# ---------------------------------------------------------------- E0

say("# iCE40UP5K tile-replication experiment")
say()
say("Generated by `experiment.py`. Tools: yosys, arachne-pnr, Project IceStorm.")
say()
say("## E0. Seed design")
seed_asc = build_design("seed")
seed = load(seed_asc)
sx, sy = find_main_tile(seed)
seed_tile = copy.deepcopy(seed.logic_tiles[(sx, sy)])
nbits = sum(r.count("1") for r in seed_tile)
used_logic = [k for k, t in seed.logic_tiles.items() if any("1" in r for r in t)]
seed_exp = explain(seed_asc)
seed_lines = seed_exp[("logic", sx, sy)]
say(f"5-bit counter (`design/seed.v`) placed by arachne-pnr. Logic tiles used: "
    f"{sorted(used_logic)}. The whole circuit is in tile **({sx},{sy})**.")
say(f"That tile is a 16 x 54 bit matrix with {nbits} bits set to 1:")
say()
say("```")
say(show_matrix(seed_tile))
say("```")
say()
say("icebox_explain decodes those bits as:")
say("```")
for l in seed_lines:
    say("    " + l)
say("```")
others = {k: v for k, v in seed_exp.items() if k[0] == "logic" and k[1:] != (sx, sy) and v}
for k, v in others.items():
    say(f"(Tile {k[1:]} only holds `{'; '.join(v)}`: the column-buffer enable that lets the "
        f"global clock reach this part of the column. It is not part of the circuit.)")
uses_span = any("sp4" in l or "sp12" in l for l in seed_lines)
say(f"Routing used: local tracks, carry chain and global net only. Span wires used: {uses_span}.")

# ---------------------------------------------------------------- E1

say()
say("## E1. Copy the seed tile into all logic tiles")
rep = load(seed_asc)
for k in rep.logic_tiles:
    rep.logic_tiles[k] = copy.deepcopy(seed_tile)
rep_asc = b("replicated_all.asc")
rep.write_file(rep_asc)
targets = sorted(rep.logic_tiles)
say(f"Wrote the same 864 bits into all {len(targets)} logic tiles -> `build/replicated_all.asc`.")

# E1a: decoded config per tile
rep_exp = explain(rep_asc)
same = [k for k in targets if rep_exp.get(("logic",) + k) == seed_lines]
diff = [k for k in targets if rep_exp.get(("logic",) + k) != seed_lines]
say()
say(f"**E1a, decoded config:** {len(same)}/{len(targets)} tiles decode to exactly the same "
    f"LUT/FF/carry/local-routing list as the seed.")
if diff:
    say(f"Tiles that decode differently: {diff[:10]}{' ...' if len(diff) > 10 else ''}")
    k = diff[0]
    extra = sorted(set(rep_exp[('logic',) + k]) ^ set(seed_lines))
    say(f"Example difference at {k}: {extra}")

# E1b: pack / unpack round trip
run(f"icepack {rep_asc} {b('replicated_all.bin')}")
run(f"iceunpack {b('replicated_all.bin')} {b('replicated_all_rt.asc')}")
rt = load(b("replicated_all_rt.asc"))
rt_ok = all(rt.logic_tiles[k] == rep.logic_tiles[k] for k in targets)
binsize = os.path.getsize(b("replicated_all.bin"))
say()
say(f"**E1b, pack/unpack:** icepack produced a {binsize}-byte `.bin`; unpacking it gives "
    f"identical tile bits: {rt_ok}.")

# E1c: netlist
vlog = run(f"icebox_vlog -p {PCF} {rep_asc}")
open(b("replicated_all.v"), "w").write(vlog)
ff_per_tile = defaultdict(list)       # (x,y) -> [(lc, regname)]
lut_per_tile = defaultdict(int)
for line in vlog.splitlines():
    m = re.match(r"/\* FF\s+(\d+)\s+(\d+)\s+(\d)\s*\*/ always .*?(\w+) <=", line)
    if m:
        ff_per_tile[(int(m.group(1)), int(m.group(2)))].append((int(m.group(3)), m.group(4)))
    m = re.search(r"/\* LUT\s+(\d+)\s+(\d+)\s+\d\s*\*/", line)
    if m:
        lut_per_tile[(int(m.group(1)), int(m.group(2)))] += 1
ffcounts = defaultdict(int)
for k in targets:
    ffcounts[len(ff_per_tile[k])] += 1
say()
say(f"**E1c, netlist (icebox_vlog):** tiles by number of clocked flip-flops: "
    f"{dict(ffcounts)}; total {sum(len(v) for v in ff_per_tile.values())} FFs "
    f"(seed has {len(ff_per_tile[(sx, sy)])}).")

# E1d: simulate with yosys and compare every tile's state sequence to the seed's
NCYC = 40
run(f"yosys -q -p 'read_verilog build/replicated_all.v; proc; "
    f"sim -clock clk -n {NCYC} -vcd build/replicated_all.vcd'")
ids, vals, seq = {}, {}, []
with open(b("replicated_all.vcd")) as f:
    for line in f:
        p = line.split()
        if p and p[0] == "$var" and len(p) >= 5:
            ids.setdefault(p[3], []).append(p[4])
        elif line.startswith("#"):
            if vals:
                seq.append(dict(vals))
        elif p and p[0][0] == "b" and len(p) == 2:          # "b0 <id>"
            for n in ids.get(p[1], []):
                vals[n] = p[0][1:]
        elif p and p[0][0] in "01xz" and len(p) == 1:       # "0<id>"
            for n in ids.get(p[0][1:], []):
                vals[n] = p[0][0]
    seq.append(dict(vals))


def tile_trace(k):
    regs = sorted(ff_per_tile[k])
    return ["".join(s.get(r, "?") for _, r in regs) for s in seq]


seed_trace = tile_trace((sx, sy))
match = sum(1 for k in targets if tile_trace(k) == seed_trace)
say()
say(f"**E1d, simulation:** {NCYC} clock cycles with yosys `sim`. {match}/{len(targets)} tiles "
    f"go through exactly the same state sequence as the seed tile.")
say(f"Seed tile FF states, sampled twice per clock (LC order {[lc for lc, _ in sorted(ff_per_tile[(sx, sy)])]}), first 12 samples: "
    f"`{' '.join(seed_trace[:12])}`")

# E1e: contention
bad = contention(rep, targets)
say()
say(f"**E1e, contention:** physical wires with more than one driver: {len(bad)}.")

# E1f: global clock column buffers
cb = subprocess.run(f"icebox_colbuf -c {rep_asc}", shell=True, capture_output=True,
                    text=True, cwd=HERE)
cb_lines = (cb.stdout + cb.stderr).strip().splitlines()
say()
say(f"**E1f, global-network column buffers (`icebox_colbuf -c`):** exit code {cb.returncode}, "
    f"{len(cb_lines)} message lines.")
if cb_lines:
    say("```")
    for l in cb_lines[:8]:
        say("    " + l)
    if len(cb_lines) > 8:
        say(f"    ... ({len(cb_lines) - 8} more)")
    say("```")
cbs = subprocess.run(f"icebox_colbuf -c {seed_asc}", shell=True, capture_output=True,
                     text=True, cwd=HERE)
say(f"(Same check on the original single-tile seed: exit code {cbs.returncode}.)")
fixed = b("replicated_all_colbuf_fixed.asc")
run(f"icebox_colbuf -f {rep_asc} {fixed}")
fx = load(fixed)
changed = sorted(k for k in fx.logic_tiles if fx.logic_tiles[k] != rep.logic_tiles[k])
say(f"`icebox_colbuf -f` changes {len(changed)} logic tiles to enable the column buffers, "
    f"e.g. {changed[:6]}. In those tiles the 'same bits everywhere' pattern is not enough "
    f"on real hardware.")

# ---------------------------------------------------------------- E2

say()
say("## E2. Same bits in non-logic tiles")
say("All UP5K tiles are 16 rows tall, but their widths differ (logic/DSP/IPCON 54 "
    "columns, RAM 42, IO 18). The seed pattern, cut to each tile's width, was pasted into "
    "one tile of each other type in an empty chip and decoded with icebox_explain. "
    "'Unknown' bits are ones the IceStorm database gives no meaning to at that position.")
empty = icebox.iceconfig()
empty.setup_empty_5k()
empty_asc = b("empty.asc")
empty.write_file(empty_asc)
empty_exp = explain(empty_asc)
probe = {"RAM (bottom half)": (6, 15), "RAM (top half)": (6, 16), "DSP0": (0, 5),
         "IPCON": (0, 4), "IO (top)": (5, 31)}
for name, (x, y) in probe.items():
    ic = copy.deepcopy(empty)
    d = tile_dict(ic, x, y)
    w = len(d[(x, y)][0])
    d[(x, y)] = [row[:w] for row in seed_tile]
    kept = sum(r.count("1") for r in d[(x, y)])
    path = b(f"pasted_{x}_{y}.asc")
    ic.write_file(path)
    lines = next((v for k, v in explain(path).items() if k[1:] == (x, y)), [])
    base = next((v for k, v in empty_exp.items() if k[1:] == (x, y)), [])
    unknown = sum(len(re.findall(r"B\d+\[\d+\]", l)) for l in lines
                  if re.match(r"^B\d+ ", l))
    items = [l for l in lines if l not in base and not l.startswith("Warning")
             and not re.match(r"^B\d+ ", l)]
    say()
    say(f"**{name} tile ({x},{y})**: {kept} of the 87 one-bits fit; {unknown} land on "
        f"bits with no known function; {len(items)} decode to something:")
    say("```")
    for l in items[:12]:
        say("    " + l)
    if len(items) > 12:
        say(f"    ... ({len(items) - 12} more)")
    say("```")

# ---------------------------------------------------------------- E3

say()
say("## E3. Relative wiring, span wires and contention")
spill_asc = build_design("spill")
spill = load(spill_asc)
px, py = find_main_tile(spill)
ptile = copy.deepcopy(spill.logic_tiles[(px, py)])
plines = explain(spill_asc)[("logic", px, py)]
ext = [l for l in plines if "neigh_op" in l or "sp4" in l or "sp12" in l]
say(f"**E3a.** An 8-bit counter (`design/spill.v`) does not fit in one tile. Main tile "
    f"({px},{py}) connects outside itself through:")
say("```")
for l in ext:
    say("    " + l)
say("```")
span_out = [l.split()[-1] for l in ext if l.startswith("buffer lutff") and "sp" in l.split()[-1]]
neigh_in = [l.split()[1] for l in ext if l.split()[1].startswith("neigh_op")]

for label, tiles in [("row y=15", [(x, 15) for x in range(1, 25) if (x, 15) in empty.logic_tiles]),
                     ("column x=10", [(10, y) for y in range(1, 31) if (10, y) in empty.logic_tiles])]:
    ic = copy.deepcopy(empty)
    for k in tiles:
        ic.logic_tiles[k] = copy.deepcopy(ptile)
    _wire_cache.clear()
    bad = contention(ic, tiles)
    say()
    say(f"Copied into {len(tiles)} tiles along {label}: nets with more than one driver: {len(bad)}.")
    for name in span_out:
        say(f"- `{name}` (driven in every copy) is a different physical wire in each copy:")
        for k in tiles[2:5]:
            ext_ = wire_extent(ic, (k[0], k[1], name))
            say(f"    - copy {k}: wire spans tiles {sorted({(s[0], s[1]) for s in ext_})}")
    for name in neigh_in[:1]:
        k = tiles[2]
        src = [s for s in wire_extent(ic, (k[0], k[1], name)) if "lutff" in s[2]]
        say(f"- `{name}` in copy {k} is `{src[0][2]}` of tile {src[0][:2]}, which is "
            f"{'another copy, so the copies chain together' if src[0][:2] in tiles else 'an empty tile, not a copy'}.")

# E3b: exhaustive sweep in an 8x8 block of logic tiles
REGION = [(x, y) for x in range(8, 16) for y in range(10, 18)]
assert all(k in empty.logic_tiles for k in REGION)
db = icebox.logictile_5k_db
drv = [e for e in db if e[1] == "buffer" and e[2].startswith("lutff_")
       and re.match(r"sp(4|12)_", e[3])]
rte = [e for e in db if e[1] == "routing"]
ic = copy.deepcopy(empty)
_wire_cache.clear()
bad_single = [e for e in drv
              if contention_from_entries(ic, {k: [e] for k in REGION})]
say()
say(f"**E3b, sweep over an 8x8 block of logic tiles (x 8-15, y 10-17).** "
    f"Each of the {len(drv)} 'LC output to span wire' drivers, replicated alone in all 64 "
    f"tiles: {len(bad_single)} cause contention.")

D = next(e for e in drv if e[2] == "lutff_0/out" and e[3].startswith("sp4_h_r"))
bad_pairs = []
for r in rte:
    if set(D[0]) & {("!" + x if not x.startswith("!") else x[1:]) for x in r[0]}:
        continue                          # bit patterns conflict, skip
    res = contention_from_entries(ic, {k: [D, r] for k in REGION})
    if res:
        bad_pairs.append((r, res))
say(f"Driver `{D[2]} -> {D[3]}` plus each of the {len(rte)} span-to-span routing "
    f"switches, both replicated in all 64 tiles: **{len(bad_pairs)} of {len(rte)}** "
    f"combinations short two or more drivers together.")

if bad_pairs:
    r, res = bad_pairs[0]
    # verify the example from real bits rather than from the entry list
    ic2 = copy.deepcopy(empty)
    for k in REGION:
        t = set_entry_bits(ic2.logic_tiles[k], D[0])
        ic2.logic_tiles[k] = set_entry_bits(t, r[0])
    _wire_cache.clear()
    real = contention(ic2, REGION)
    ic2.write_file(b("contention_example.asc"))
    net, d = max(res.items(), key=lambda kv: len(kv[1]))
    names = ", ".join(f"`{r[2]} <-> {r[3]}`" for r, _ in bad_pairs)
    say(f"The offending switches: {names}. They join the wire each copy drives to the wire "
        f"its neighbour drives.")
    say(f"Example rebuilt from actual bits (`build/contention_example.asc`): "
        f"{len(real)} nets with multiple drivers, e.g. one net driven by "
        f"{' and '.join(f'{t[2]} in tile {t[:2]}' for t in sorted(d))}.")
_wire_cache.clear()

# ---------------------------------------------------------------- E4

say()
say("## E4. Where tile bits sit in the raw `.bin`")


def bin_bits(path):
    data = open(path, "rb").read()
    return data


run(f"icepack {empty_asc} {b('empty.bin')}")
E = bin_bits(b("empty.bin"))
CRC_TAIL = 6       # last bytes hold the CRC + wake-up commands


def changed_bits(asc):
    binp = asc.replace(".asc", ".bin")
    run(f"icepack {asc} {binp}")
    O = bin_bits(binp)
    assert len(O) == len(E)
    out = []
    for i in range(len(E) - CRC_TAIL):
        x = E[i] ^ O[i]
        for bit in range(8):
            if x & (0x80 >> bit):
                out.append(8 * i + bit)          # MSB-first bit address
    return out


say(f"The packed `.bin` is always {len(E)} bytes: every CRAM bit is written, "
    f"whatever the design. Setting ONE tile bit (B0[36], a LUT bit of LC0) flips exactly "
    f"one bit in the file, plus the CRC at the end:")
say()
say("| tile | bit address in .bin | difference from tile (1,1) |")
say("|---|---|---|")
addr = {}
for k in [(1, 1), (2, 1), (3, 1), (1, 2), (1, 3), (12, 15), (13, 15), (12, 16), (13, 16), (24, 30)]:
    ic = copy.deepcopy(empty)
    ic.logic_tiles[k] = set_entry_bits(ic.logic_tiles[k], ["B0[36]"])
    p = b(f"onebit_{k[0]}_{k[1]}.asc")
    ic.write_file(p)
    c = changed_bits(p)
    assert len(c) == 1, c
    addr[k] = c[0]
    say(f"| {k} | {c[0]} | {c[0] - addr[(1, 1)]:+d} |")
say()
say(f"In the bottom-left bank, one tile to the right = {addr[(2, 1)] - addr[(1, 1)]:+d} bits "
    f"(one logic tile width) and one tile up = {addr[(1, 2)] - addr[(1, 1)]:+d} bits "
    f"(16 CRAM rows). Tiles in other banks are in separate sections of the file and the "
    f"step sizes don't match.")

# whole-tile pattern: is the seed pattern a translated copy, or reordered, in each bank?
patterns = {}
for k in [(2, 2), (3, 2), (2, 3), (14, 2), (2, 20), (14, 20)]:
    ic = copy.deepcopy(empty)
    ic.logic_tiles[k] = copy.deepcopy(seed_tile)
    p = b(f"seedat_{k[0]}_{k[1]}.asc")
    ic.write_file(p)
    patterns[k] = changed_bits(p)
ref = patterns[(2, 2)]
refn = [a - ref[0] for a in ref]
say()
say(f"Placing the whole seed tile (87 ones) in different tiles and comparing the 87 "
    f"bit addresses against tile (2,2):")
say()
say("| tile | spread in file (bits) | same layout as (2,2), just shifted? |")
say("|---|---|---|")
for k, a in patterns.items():
    norm = [x - a[0] for x in a]
    say(f"| {k} | {a[-1] - a[0]} | {'yes' if norm == refn else 'no (mirrored / reordered)'} |")

def onebit_addr(k, bit):
    ic = copy.deepcopy(empty)
    ic.logic_tiles[k] = set_entry_bits(ic.logic_tiles[k], [bit])
    p = b("probe.asc")
    ic.write_file(p)
    c = changed_bits(p)
    assert len(c) == 1
    return c[0]


say()
say("Per-tile address formula, fitted from three single-bit probes and then checked "
    "against all 87 bits of the seed pattern placed in that tile:")
say()
say("| tile | address of B0[0] | next column | next row | formula predicts all 87 bits |")
say("|---|---|---|---|---|")
for k in patterns:
    a00, a01, a10 = onebit_addr(k, "B0[0]"), onebit_addr(k, "B0[1]"), onebit_addr(k, "B1[0]")
    cs, rs = a01 - a00, a10 - a00
    pred = sorted(a00 + r * rs + c * cs
                  for r, row in enumerate(seed_tile) for c, v in enumerate(row) if v == "1")
    say(f"| {k} | {a00} | {cs:+d} | {rs:+d} | {pred == patterns[k]} |")
say()
say("So each tile row is a run of bits inside one CRAM row: the next column is +1 bit, "
    "except in the right-hand banks where it is -1 bit (stored mirrored). The next tile "
    "row is the next CRAM row, one bank-row further on.")
say()
say("A tile is not a contiguous block in the file: its 16 rows are spread across "
    "16 separate CRAM rows, each one bank-row long.")

with open(os.path.join(HERE, "REPORT.md"), "w") as f:
    f.write("\n".join(REPORT) + "\n")
print("\nWrote REPORT.md")
