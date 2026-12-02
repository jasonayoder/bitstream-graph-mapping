#!/usr/bin/env python3
"""
Anatomy of an iCE40UP5K logic tile, and a test of a "local-only" genome.

1. Classifies every one of the 16 x 54 = 864 config bits of a logic tile
   (from the IceStorm database) into a functional category.
2. Defines an evolvable genome that only touches logic function and local
   connectivity, and checks it by sampling random genomes:
     - nothing outside the tile/neighbourhood is used (no span wires),
     - identical behaviour wherever it is placed,
     - no contention when replicated,
   and compares it with naive raw-bit mutation.
3. Records what neighbour inputs resolve to at array edges / next to RAM.

Writes build/anatomy.json (used by slides/make_figures.py) and
TILE_ANATOMY.md. Run after experiment.py (it reuses build/seed.asc).
"""
import copy
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, "/usr/local/bin")
import icebox  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BUILD = os.path.join(HERE, "build")
random.seed(1)

DB = icebox.logictile_5k_db
OUT = {}
MD = []


def say(s=""):
    print(s)
    MD.append(s)


def bitpos(b):
    m = re.match(r"!?B(\d+)\[(\d+)\]", b)
    return int(m.group(1)), int(m.group(2))


# ------------------------------------------------------------ 1. categories
def category(e):
    kind = e[1]
    if kind.startswith("LC_"):
        return "lc"
    if kind == "routing":
        return "routing"
    if kind in ("ColBufCtrl",):
        return "colbuf"
    if kind in ("NegClk",):
        return "global"
    if kind in ("CarryInSet",):
        return "carry"
    d = e[3]
    if d.startswith("lutff_global"):
        return "global"
    if re.match(r"lutff_\d/in_", d):
        return "lcin"
    if d.startswith("local_g"):
        return "track"
    if re.match(r"sp(4|12)", d):
        return "spandrv"
    if d.startswith("glb2local"):
        return "global"
    if d.startswith("carry_in_mux"):
        return "carry"
    raise ValueError(e)


grid = [["unused"] * 54 for _ in range(16)]
for e in DB:
    c = category(e)
    for b in e[0]:
        r, col = bitpos(b)
        if c == "lc":
            # split LC bits into LUT truth table vs. LC config (carry/DFF/set-reset)
            bitnum = (col - 36) + 10 * (r % 2)
            c2 = "lccfg" if bitnum in (8, 9, 18, 19) else "lut"
            grid[r][col] = c2
        else:
            assert grid[r][col] in ("unused", c), (r, col, grid[r][col], c)
            grid[r][col] = c
counts = Counter(v for row in grid for v in row)
OUT["grid"] = grid
OUT["counts"] = dict(counts)
say("# Logic tile anatomy (iCE40UP5K)")
say()
say("Every bit of the 16 x 54 logic tile belongs to at most one function:")
say()
for k, v in counts.most_common():
    say(f"- {k}: {v}")

# LC sub-fields (for labelling): which seq bit is which
SEQ_NAMES = {8: "CarryEnable", 9: "DffEnable", 18: "Set_NoReset", 19: "AsyncSetReset"}
lccfg = {}
for i in range(8):
    for bitnum, name in SEQ_NAMES.items():
        r = 2 * i + bitnum // 10
        c = 36 + bitnum % 10
        lccfg[f"{r},{c}"] = f"LC{i} {name}"
OUT["lccfg_names"] = lccfg

# ------------------------------------------------------------ mux structure
muxes = defaultdict(list)     # dst -> entries
for e in DB:
    if e[1] == "buffer":
        muxes[e[3]].append(e)


def mux_bits(es):
    return sorted({bitpos(b) for e in es for b in e[0]})


def is_local_src(s):
    return s.startswith("lutff_") or s.startswith("neigh_op_")


track_info, lcin_info = {}, {}
for d, es in muxes.items():
    if d.startswith("local_g"):
        track_info[d] = {"bits": mux_bits(es),
                         "local": [e[2] for e in es if is_local_src(e[2])],
                         "span": [e[2] for e in es if not is_local_src(e[2])]}
    if re.match(r"lutff_\d/in_", d):
        lcin_info[d] = {"bits": mux_bits(es), "srcs": [e[2] for e in es]}
n_local = Counter(len(v["local"]) for v in track_info.values())
n_all = Counter(len(v["local"]) + len(v["span"]) for v in track_info.values())
lcin_nonlocal = sorted({s for v in lcin_info.values() for s in v["srcs"]
                        if not (s.startswith("local_g") or s.startswith("lutff_"))})
say()
say(f"Local track muxes: {len(track_info)} tracks, choices per track {dict(n_all)}, "
    f"of which local (own LC output or neighbour output): {dict(n_local)}.")
say(f"LC input muxes: {len(lcin_info)} inputs; sources other than local tracks / carry: "
    f"{lcin_nonlocal or 'none'}.")
OUT["track_example"] = {"dst": "local_g0_0", **track_info["local_g0_0"]}
OUT["lcin_example"] = {"dst": "lutff_0/in_0", **lcin_info["lutff_0/in_0"]}
OUT["track_local_frac"] = sum(n_local.elements()) / sum(n_all.elements())

# ------------------------------------------------------------ 2. genome
seed = icebox.iceconfig()
seed.read_file(os.path.join(BUILD, "seed.asc"))
seed_tile = None
for (x, y), t in seed.logic_tiles.items():
    if sum(r.count("1") for r in t) > 50:
        seed_tile = t
assert seed_tile

# "template" bits = the clock/global setup copied from the seed (glb_netwk_4 -> clk)
TEMPLATE_CATS = {"global"}
ZERO_CATS = {"spandrv", "routing", "carry"}
FREE_CATS = {"lut", "lccfg"}            # evolved as raw bits
TRACK_GENES = sorted(track_info)         # evolved as "pick one local source"
LCIN_GENES = sorted(lcin_info)           # evolved as "pick one track / cascade / carry"
MUX_BITS = {d: mux_bits(muxes[d]) for d in TRACK_GENES + LCIN_GENES}
cascade = [e for e in DB if e[1] == "buffer" and e[2].endswith("/lout")]
say(f"LUT cascade buffers (separate enable bit, share an LC input with the mux): "
    f"{[(e[2], e[3], e[0]) for e in cascade]}")
OUT["cascade"] = [[e[2], e[3], e[0]] for e in cascade]


# ---- "Thompson mode": closer to Thompson's 1996 XC6216 setup (nearest-neighbour cells,
# no clock). Three restrictions on top of the local genome:
#   1. no clock: DffEnable (and the other LC config bits) forced 0, clock/global bits 0
#      instead of copied from the template, so every LC is combinational;
#   2. 4-neighbourhood: track genes drop the diagonal neighbours (tnl, tnr, bnl, bnr);
#   3. no hard-wired LC-to-LC paths: LUT cascade (lout) and carry-in are never selected.
DIAGONAL = re.compile(r"neigh_op_(tnl|tnr|bnl|bnr)_\d")
THOMPSON_FREE_CATS = {"lut"}             # lccfg (carry/DFF/set-reset) stays 0


def thompson_track_ok(src):
    return not DIAGONAL.match(src)


def thompson_lcin_ok(src):
    return src.startswith("local_g")    # excludes lutff_*/lout (cascade) and carry_in_mux


def random_genome(mode="local"):
    """mode "local": the constrained local genome; "thompson": see the notes above."""
    assert mode in ("local", "thompson")
    th = mode == "thompson"
    g = {"mode": mode, "free": {}, "track": {}}
    free = THOMPSON_FREE_CATS if th else FREE_CATS
    for r in range(16):
        for c in range(54):
            if grid[r][c] in free:
                g["free"][(r, c)] = random.choice("01")
    for d in TRACK_GENES:
        srcs = [s for s in track_info[d]["local"] if not th or thompson_track_ok(s)]
        g["track"][d] = random.choice([None] + srcs)
    for d in LCIN_GENES:
        srcs = [s for s in lcin_info[d]["srcs"] if not th or thompson_lcin_ok(s)]
        g["track"][d] = random.choice([None] + srcs)
    return g


def genome_to_tile(g):
    rows = [["0"] * 54 for _ in range(16)]
    if g.get("mode", "local") == "local":   # Thompson mode: no clock, so no template bits
        for r in range(16):
            for c in range(54):
                if grid[r][c] in TEMPLATE_CATS:
                    rows[r][c] = seed_tile[r][c]
    for (r, c), v in g["free"].items():
        rows[r][c] = v
    for d, src in g["track"].items():
        for (r, c) in MUX_BITS[d]:          # clear the whole mux first: exactly one source
            rows[r][c] = "0"
        if src is None:
            continue
        e = next(e for e in muxes[d] if e[2] == src)
        for b in e[0]:
            r, c = bitpos(b)
            rows[r][c] = "0" if b.startswith("!") else "1"
    return ["".join(r) for r in rows]


def random_raw_tile(cats):
    """Naive mutation: random bits in the given categories, template elsewhere."""
    rows = [["0"] * 54 for _ in range(16)]
    for r in range(16):
        for c in range(54):
            if grid[r][c] in TEMPLATE_CATS:
                rows[r][c] = seed_tile[r][c]
            elif grid[r][c] in cats:
                rows[r][c] = random.choice("01")
    return ["".join(r) for r in rows]


import experiment_lib as X  # noqa: E402  (helpers shared with experiment.py)

empty = icebox.iceconfig()
empty.setup_empty_5k()
INTERIOR = [k for k in empty.logic_tiles
            if 2 <= k[0] <= 23 and 2 <= k[1] <= 29 and k[0] not in (5, 7, 18, 20)]
REGION = [(x, y) for x in range(8, 14) for y in range(10, 16)]


def analyse(tiles_for, label, n):
    span_reads = 0
    track_total = 0
    tracks_span = 0
    bad_place = 0
    cont = 0
    single = 0
    for _ in range(n):
        t = tiles_for()
        # (a) what is connected
        ic = copy.deepcopy(empty)
        k0 = random.choice(INTERIOR)
        ic.logic_tiles[k0] = t
        ents = X.active_entries(ic, *k0)
        spans = [e for e in ents if re.search(r"sp(4|12)", e[2] + " " + e[3])
                 or e[1] == "routing"]
        span_reads += bool(spans)
        X._wire_cache.clear()
        single += bool(X.contention(ic, [k0]))
        for e in ents:
            if e[3].startswith("local_g"):
                track_total += 1
                tracks_span += not is_local_src(e[2])
        # (b) same decoded config in 4 other tiles
        ref = sorted(tuple(map(str, e[1:])) for e in ents)
        for k in random.sample(INTERIOR, 4):
            ic2 = copy.deepcopy(empty)
            ic2.logic_tiles[k] = t
            if sorted(tuple(map(str, e[1:])) for e in X.active_entries(ic2, *k)) != ref:
                bad_place += 1
                break
        # (c) contention when tiled over a 6x6 block
        ic3 = copy.deepcopy(empty)
        for k in REGION:
            ic3.logic_tiles[k] = t
        X._wire_cache.clear()
        cont += bool(X.contention(ic3, REGION))
    res = {"label": label, "n": n,
           "uses_span_or_routing": span_reads,
           "tracks_reading_span": tracks_span, "tracks_used": track_total,
           "placement_mismatch": bad_place, "contention": cont,
           "single_tile_contention": single}
    say(f"- **{label}** ({n} samples): genomes touching span wires or routing switches "
        f"{span_reads}/{n}; local tracks fed from span wires {tracks_span}/{track_total}; "
        f"decode differs between placements {bad_place}/{n}; contention inside one tile "
        f"{single}/{n}; contention when tiled 6x6 {cont}/{n}")
    return res


say()
say("## Random-genome test")
N = 60
OUT["genome_tests"] = [
    analyse(lambda: genome_to_tile(random_genome()), "Constrained local genome", N),
    analyse(lambda: random_raw_tile(FREE_CATS | {"lcin", "track"}),
            "Raw random bits in LUT + LC + input-mux + track-mux bits", N),
    analyse(lambda: random_raw_tile(FREE_CATS | {"lcin", "track", "spandrv", "routing"}),
            "Raw random bits everywhere except clock setup", N),
    analyse(lambda: genome_to_tile(random_genome("thompson")), "Thompson-mode genome", N),
]


def thompson_violations(t, k):
    """Decode tile t placed at k and list anything Thompson mode forbids."""
    bad = []
    for i in range(8):                       # LC config bits: carry, DFF, set/reset
        for bitnum, nm in SEQ_NAMES.items():
            if t[2 * i + bitnum // 10][36 + bitnum % 10] == "1":
                bad.append(f"LC{i} {nm}")
    for r in range(16):
        for c in range(54):
            if grid[r][c] in ("global", "colbuf", "carry", "spandrv", "routing") and t[r][c] == "1":
                bad.append(f"{grid[r][c]} bit B{r}[{c}]")
    ic = copy.deepcopy(empty)
    ic.logic_tiles[k] = t
    for e in X.active_entries(ic, *k):
        if DIAGONAL.match(e[2]) or e[2].endswith("/lout") or e[2] == "carry_in_mux" \
                or e[3].startswith("lutff_global"):
            bad.append(f"{e[2]} -> {e[3]}")
    return bad


say()
say("## Thompson-mode check")
TH_N = 200
th_bad = th_used = th_diag_offered = 0
th_src = Counter()
for _ in range(TH_N):
    g = random_genome("thompson")
    t = genome_to_tile(g)
    v = thompson_violations(t, random.choice(INTERIOR))
    th_bad += bool(v)
    for d in TRACK_GENES:
        s = g["track"][d]
        if s:
            th_used += 1
            th_src[re.sub(r"_\d$", "", s.replace("lutff_", "own_lc_").replace("/out", ""))] += 1
th_track_alleles = sorted({1 + sum(thompson_track_ok(s) for s in track_info[d]["local"])
                           for d in TRACK_GENES})
th_lcin_alleles = sorted({1 + sum(thompson_lcin_ok(s) for s in lcin_info[d]["srcs"])
                          for d in LCIN_GENES})
OUT["thompson"] = {
    "samples": TH_N, "with_violations": th_bad,
    "free_bits": sum(1 for r in grid for v in r if v in THOMPSON_FREE_CATS),
    "track_alleles": th_track_alleles, "lcin_alleles": th_lcin_alleles,
    "track_sources_used": dict(th_src),
}
say(f"- {TH_N} random Thompson-mode genomes, decoded in a random interior tile: "
    f"{th_bad} with a DFF/carry/clock bit, a diagonal neighbour, a cascade or carry-in source")
say(f"- Genome: {OUT['thompson']['free_bits']} raw LUT bits; track genes with "
    f"{th_track_alleles} alleles (groups 0-1: own, top, bot, lft; groups 2-3: own, rgt); "
    f"LC-input genes with {th_lcin_alleles} alleles (15-16 local tracks + unconnected)")
say(f"- Track sources picked: {dict(sorted(th_src.items()))}")

# genome size
OUT["genome_size"] = {
    "free_bits": sum(1 for r in grid for v in r if v in FREE_CATS),
    "track_genes": len(TRACK_GENES),
    "track_alleles": 1 + max(n_local),
    "lcin_genes": len(LCIN_GENES),
    "lcin_alleles": sorted({1 + len(v["srcs"]) for v in lcin_info.values()}),
    "lcin_bits": counts["lcin"], "track_bits": counts["track"],
    "template_bits": sum(1 for r in grid for v in r if v in TEMPLATE_CATS),
    "zero_bits": sum(1 for r in grid for v in r if v in ZERO_CATS),
    "colbuf_bits": counts["colbuf"],
}
say()
say(f"Genome: {OUT['genome_size']}")

# ------------------------------------------------------------ 3. edges
say()
say("## What neighbour inputs connect to at the edges")
edge = {}
for (x, y, name) in [(10, 15, "neigh_op_lft_0"), (1, 15, "neigh_op_lft_0"),
                     (24, 15, "neigh_op_rgt_0"), (5, 15, "neigh_op_rgt_0"),
                     (7, 15, "neigh_op_lft_0"), (10, 30, "neigh_op_top_0"),
                     (10, 1, "neigh_op_bot_0")]:
    segs = empty.expand_net((x, y, name))
    drv = [s for s in segs if s[:2] != (x, y)]
    tt = {(s[0], s[1]): empty.tile_type(s[0], s[1]) for s in drv}
    desc = ", ".join(f"{s[2]} of {tt[(s[0], s[1])]} tile {(s[0], s[1])}" for s in drv) or "nothing"
    edge[f"{x},{y},{name}"] = desc
    say(f"- `{name}` in logic tile ({x},{y}) -> {desc}")
OUT["edges"] = edge

# floorplan
fp = {}
for x in range(empty.max_x + 1):
    for y in range(empty.max_y + 1):
        try:
            fp[f"{x},{y}"] = empty.tile_type(x, y)
        except AssertionError:
            fp[f"{x},{y}"] = "none"
OUT["floorplan"] = fp
OUT["colbuf_tiles"] = sorted({f"{e[0]},{e[1]}" for e in empty.colbuf_db()})
OUT["seed_tile"] = seed_tile

json.dump(OUT, open(os.path.join(BUILD, "anatomy.json"), "w"), indent=1)
open(os.path.join(HERE, "TILE_ANATOMY.md"), "w").write("\n".join(MD) + "\n")
print("wrote build/anatomy.json, TILE_ANATOMY.md")
