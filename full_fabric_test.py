#!/usr/bin/env python3
"""
Full-fabric stress test for graph_asc: one node in every logic cell of the UP5K
(660 tiles x 8 LCs = 5280 nodes).

Graph
  - "spine": a chain through every LC. Logic tiles form three islands separated by
    the RAM columns (x = 6, 19); neighbour links cannot cross them, so the spine is
    one serpentine chain per island.
  - extra random neighbour edges, up to 4 inputs per node, kept only where the
    destination tile still routes (densest packing the router finds).
  - ~50% combinational nodes; combinational inputs only come from registered nodes
    or earlier spine nodes, so there are no combinational loops.

Checks for unexpected collisions
  1. placement uses every LC exactly once
  2. no bit outside the five graph subsets (+ column buffers) is set in any logic tile
  3. no span-wire buffer or routing switch is on anywhere in the logic fabric
  4. net-level contention across the whole fabric (no wire with two drivers)
  5. icebox_colbuf: column buffers repaired, repair touches only ColBufCtrl bits
  6. icepack deterministic; .bin -> .asc round trip identical
  7. decompiled graph (IceStorm db + wire tracing) == compiled graph, every edge
  8. yosys simulation: every node output vs a reference model of the graph

Writes FULL_FABRIC.md.
"""
import copy
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import graph_asc as G           # noqa: E402
import experiment_lib as X      # noqa: E402
import icebox                   # noqa: E402

T0 = time.time()
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


def lap():
    return f"{time.time() - T0:.0f}s"


MAX = os.environ.get("DENSITY") == "max"      # every node asks for 4 inputs
rnd = random.Random(2026)
empty = G._empty
ISLANDS = [range(1, 6), range(7, 19), range(20, 25)]
YS = range(1, 31)
for xs in ISLANDS:
    assert all((x, y) in empty.logic_tiles for x in xs for y in YS)
assert sum(len(xs) for xs in ISLANDS) * len(YS) == len(empty.logic_tiles) == 660

# ------------------------------------------------------------------ spine order
order = []                        # list of (x, y, lc) in spine order, per island
island_of = {}
for ii, xs in enumerate(ISLANDS):
    xs = list(xs)
    for yi, y in enumerate(YS):
        row = xs if yi % 2 == 0 else xs[::-1]
        for x in row:
            lcs = range(8) if (len(order) // 8) % 2 == 0 else range(8)
            for lc in lcs:
                order.append((x, y, lc))
                island_of[(x, y, lc)] = ii
pos = {i: p for i, p in enumerate(order)}
N = len(pos)
assert N == 5280 and len(set(pos.values())) == N

graph = {i: {"dff": rnd.random() < 0.5, "inputs": []} for i in range(N)}
starts = set()
for i in range(N):
    if i == 0 or island_of[pos[i]] != island_of[pos[i - 1]]:
        starts.add(i)
        continue
    graph[i]["inputs"].append(i - 1)          # spine edge
spine_edges = sum(len(v["inputs"]) for v in graph.values())

# ------------------------------------------------------------------ dense extra edges
at = {p: i for i, p in pos.items()}
by_tile = defaultdict(list)
for i, p in pos.items():
    by_tile[p[:2]].append(i)


def candidates(i):
    x, y, _ = pos[i]
    out = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for lc in range(8):
                j = at.get((x + dx, y + dy, lc))
                if j is None or island_of[pos[j]] != island_of[pos[i]]:
                    continue
                if j in graph[i]["inputs"]:
                    continue
                if not graph[i]["dff"] and not (graph[j]["dff"] or j < i):
                    continue                 # keep combinational logic acyclic
                if j == i and not graph[i]["dff"]:
                    continue
                out.append(j)
    return out


def tile_routes(tile):
    nodes = sorted(by_tile[tile], key=lambda n: pos[n])
    try:
        G.route_tile(tile, nodes, graph, pos, G.tile_rng(0, tile, nodes, graph, pos))
        return True
    except G.RouteError:
        return False


tried = kept = 0
for tile in sorted(by_tile):
    assert tile_routes(tile), f"spine alone does not route in {tile}"
    for i in sorted(by_tile[tile], key=lambda n: pos[n]):
        want = 4 if MAX else rnd.randint(1, 4)
        cands = candidates(i)
        rnd.shuffle(cands)
        for j in cands:
            if len(graph[i]["inputs"]) >= want:
                break
            tried += 1
            graph[i]["inputs"].append(j)
            if tile_routes(tile):
                kept += 1
            else:
                graph[i]["inputs"].pop()
for i in graph:
    graph[i]["lut"] = G.random_lut(len(graph[i]["inputs"]), rnd)
E = sum(len(v["inputs"]) for v in graph.values())
indeg = Counter(len(v["inputs"]) for v in graph.values())
cross = sum(1 for i, v in graph.items() for s in v["inputs"] if pos[s][:2] != pos[i][:2])
say("# Full-fabric test: 5280 nodes" + (" (maximum density: every node asks for 4 inputs)" if MAX else ""))
say()
say(f"- Nodes: {N} (every LC of all 660 logic tiles); registered: {sum(v['dff'] for v in graph.values())}")
say(f"- Spine edges: {spine_edges} (3 serpentine chains, one per RAM-separated island; starts at nodes {sorted(starts)})")
say(f"- Extra edges tried / kept: {tried} / {kept}")
say(f"- Total edges: {E}; edges between tiles: {cross}; self-loops: "
    f"{sum(1 for i, v in graph.items() if i in v['inputs'])}")
say(f"- Inputs per node: {dict(sorted(indeg.items()))}  (mean {E / N:.2f})")
say(f"- Graph built in {lap()}")

# ------------------------------------------------------------------ compile
template = G.load_template()
ic, phys = G.compile_graph(graph, template, pos, seed=0)
asc = os.path.join(G.BUILD, "full_max.asc" if MAX else "full.asc")
ic.write_file(asc)
say(f"- Compiled in {lap()}")
say()
say("## Collision checks")
say()
results = {}

# 1. placement
results["1. every LC used exactly once"] = len(set(pos.values())) == N == 8 * len(by_tile)

# 2. stray bits
allowed = set()
for j in range(8):
    allowed |= {G.lut_pos(j, k) for k in range(16)} | {G.dff_pos(j)}
for bits in G.MUX_BITS.values():
    allowed |= set(bits)
allowed |= {(r, c) for e in G.DB if e[1] == "buffer" and e[3] == "lutff_global/clk"
            for r, c, _ in G._pat(e)}
allowed |= {(r, 7) for r in range(8, 16)}          # ColBufCtrl
stray = [(t, r, c) for t, rows in ic.logic_tiles.items() for r in range(16) for c in range(54)
         if rows[r][c] == "1" and (r, c) not in allowed]
results["2. no set bit outside the graph subsets"] = not stray

# 3. span / routing
span_on = []
for t in ic.logic_tiles:
    for e in X.active_entries(ic, *t):
        if e[1] == "routing" or re.search(r"sp(4|12)_", e[2] + " " + e[3]):
            span_on.append((t, e[2], e[3]))
results["3. no span-wire buffer or routing switch on"] = not span_on
say(f"- stray bits: {len(stray)}; span/routing switches on: {len(span_on)}  ({lap()})")

# 4. contention
X._wire_cache.clear()
cont = X.contention(ic, list(ic.logic_tiles))
results["4. no wire with two drivers (net level, whole fabric)"] = not cont
say(f"- multi-driver nets: {len(cont)}  ({lap()})")

# 5. column buffers
fixed = os.path.join(G.BUILD, "full_colbuf.asc")
r = G.subprocess.run(f"icebox_colbuf -c {asc}", shell=True, capture_output=True, text=True)
before_msgs = (r.stdout + r.stderr).count("Missing driver")
G.run(f"icebox_colbuf -f {asc} {fixed}")
r2 = G.subprocess.run(f"icebox_colbuf -c {fixed}", shell=True, capture_output=True, text=True)
fx = icebox.iceconfig()
fx.read_file(fixed)
colbuf_changes = [(t, rr, cc) for t in ic.logic_tiles for rr in range(16) for cc in range(54)
                  if ic.logic_tiles[t][rr][cc] != fx.logic_tiles[t][rr][cc]]
only_colbuf = all(cc == 7 and rr >= 8 for _, rr, cc in colbuf_changes)
results["5. column buffers repaired, repair touched only ColBufCtrl bits"] = r2.returncode == 0 and only_colbuf
say(f"- colbuf: {before_msgs} missing drivers before fix; {len(colbuf_changes)} bits set by the fix; "
    f"check after fix exit {r2.returncode}; only ColBufCtrl bits: {only_colbuf}")

# 6. pack determinism + round trip
G.run(f"icepack {fixed} {G.BUILD}/full_a.bin && icepack {fixed} {G.BUILD}/full_b.bin")
G.run(f"iceunpack {G.BUILD}/full_a.bin {G.BUILD}/full_rt.asc")
rt = icebox.iceconfig()
rt.read_file(f"{G.BUILD}/full_rt.asc")
same_rt = all(rt.logic_tiles[t] == fx.logic_tiles[t] for t in fx.logic_tiles)
results["6. icepack deterministic and .bin -> .asc identical"] = \
    G.sha(f"{G.BUILD}/full_a.bin") == G.sha(f"{G.BUILD}/full_b.bin") and same_rt
say(f"- .bin size {os.path.getsize(f'{G.BUILD}/full_a.bin')} bytes  ({lap()})")

# 7. decompile
back = G.decompile(rt, list(rt.logic_tiles))
same = G.canon(back) == G.canon(phys)
edges_back = sum(1 for v in back.values() for s in v["inputs"] if s is not None)
results["7. decompiled graph == compiled graph"] = same
say(f"- decompiled: {len(back)} nodes, {edges_back} edges  ({lap()})")

# 8. simulation
mism, tog, ncyc = G.simulate_compare(graph, pos, f"{G.BUILD}/full_rt.asc", "full", cycles=40)
unobs = G.simulate_compare.unobserved
results["8. simulation: every node output matches the reference model"] = mism == 0
say(f"- simulation: {ncyc} samples, {mism} mismatching nodes, {tog} nodes toggled, "
    f"{unobs} not emitted by icebox_vlog  ({lap()})")

say()
say("| check | result |")
say("|---|---|")
for k, v in results.items():
    say(f"| {k} | {'PASS' if v else 'FAIL'} |")

# routing pressure: how full the tiles got
tracks_used = Counter()
pins_used = Counter()
for t in rt.logic_tiles:
    ents = X.active_entries(rt, *t)
    tracks_used[sum(1 for e in ents if e[3].startswith("local_g"))] += 1
    pins_used[sum(1 for e in ents if re.match(r"lutff_\d/in_", e[3]))] += 1
say()
say(f"Local tracks used per tile (of 32): min {min(tracks_used)}, max {max(tracks_used)}, "
    f"mean {sum(k * v for k, v in tracks_used.items()) / 660:.1f}")
say(f"LC inputs used per tile (of 32): min {min(pins_used)}, max {max(pins_used)}, "
    f"mean {sum(k * v for k, v in pins_used.items()) / 660:.1f}")
say(f"Total time {lap()}")
open(os.path.join(HERE, "FULL_FABRIC_MAX.md" if MAX else "FULL_FABRIC.md"), "w").write("\n".join(MD) + "\n")
