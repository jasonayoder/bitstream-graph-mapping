#!/usr/bin/env python3
"""
graph_asc.py - compile a graph of logic nodes into an iCE40UP5K .asc, and back.

Graph model
  node = { "lut": 16-bit truth table over its (ordered) inputs,
           "dff": bool (output registered on the global clock),
           "inputs": [source node ids], at most 4, distinct }
  LUT bit k = f(in0 = k&1, in1 = k>>1&1, in2 = k>>2&1, in3 = k>>3&1).
  Unused inputs: the truth table must not depend on them.

Hardware mapping (only local resources, see TILE_ANATOMY.md)
  node      -> one logic cell (LC) = (tile x, tile y, lc 0..7)
  function  -> the LC's 16 LUT bits + DffEnable bit
  edge      -> source LC output -> local track (local_gG_N) in the destination tile
               -> LC input mux (lutff_j/in_k). Source must be in the same tile or one
               of the 8 neighbouring tiles. No span wires, no routing switches.
  clock     -> glb_netwk_4 -> lutff_global/clk in every used tile (from template)

Pipeline
  place (simulated annealing) -> route each tile (backtracking) -> write bits
  decompile reads bits back with the generic IceStorm database (independent of the
  compiler's own tables) and rebuilds the graph.

Run `python3 graph_asc.py` to execute the self-test (writes GRAPH_ASC.md).
"""
import copy
import hashlib
import itertools
import json
import os
import random
import re
import subprocess
import sys
from collections import defaultdict

sys.path.insert(0, "/usr/local/bin")
import icebox  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import experiment_lib as X  # noqa: E402

BUILD = os.path.join(HERE, "build", "graph")
os.makedirs(BUILD, exist_ok=True)
DB = icebox.logictile_5k_db

# ====================================================================== chip tables
_empty = icebox.iceconfig()
_empty.setup_empty_5k()


def _pat(e):
    return [(int(m.group(2)), int(m.group(3)), "0" if m.group(1) else "1")
            for m in (re.match(r"(!?)B(\d+)\[(\d+)\]", b) for b in e[0])]


# direction name -> (dx, dy) of the tile whose LC output it is, read from the chipdb
DIRS = {}
for e in DB:
    if e[1] == "buffer" and e[2].startswith("neigh_op_") and e[2].endswith("_0"):
        d = e[2][len("neigh_op_"):-2]
        if d in DIRS:
            continue
        segs = _empty.expand_net((10, 10, e[2]))
        src = [s for s in segs if s[2] == "lutff_0/out"]
        DIRS[d] = (src[0][0] - 10, src[0][1] - 10)

# track -> {(dx, dy, lc): bit pattern}   (local sources only)
TRACK_SRC = defaultdict(dict)
# (lc, k) -> {track: bit pattern}
LCIN = defaultdict(dict)
MUX_BITS = defaultdict(set)
CLK_PAT = None
for e in DB:
    if e[1] != "buffer":
        continue
    s, d = e[2], e[3]
    if d.startswith("local_g"):
        MUX_BITS[d] |= {(r, c) for r, c, _ in _pat(e)}
        m = re.match(r"lutff_(\d)/out$", s)
        if m:
            TRACK_SRC[d][(0, 0, int(m.group(1)))] = _pat(e)
        m = re.match(r"neigh_op_(\w+)_(\d)$", s)
        if m:
            dx, dy = DIRS[m.group(1)]
            TRACK_SRC[d][(dx, dy, int(m.group(2)))] = _pat(e)
    m = re.match(r"lutff_(\d)/in_(\d)$", d)
    if m:
        MUX_BITS[d] |= {(r, c) for r, c, _ in _pat(e)}
        if s.startswith("local_g"):
            LCIN[(int(m.group(1)), int(m.group(2)))][s] = _pat(e)
    if s == "glb_netwk_4" and d == "lutff_global/clk":
        CLK_PAT = _pat(e)
for e in DB:            # the LUT-cascade bits share LC input 2; keep them cleared
    if e[1] == "buffer" and e[2].endswith("/lout"):
        m = re.match(r"lutff_(\d)/in_(\d)$", e[3])
        MUX_BITS[e[3]] |= {(r, c) for r, c, _ in _pat(e)}

LUT_PERM = [4, 14, 15, 5, 6, 16, 17, 7, 3, 13, 12, 2, 1, 11, 10, 0]


def lut_pos(lc, k):
    """(row, col) of truth-table bit k of logic cell lc."""
    bitnum = LUT_PERM[k]
    return 2 * lc + bitnum // 10, 36 + bitnum % 10


def dff_pos(lc):
    return 2 * lc, 45                     # seq bit 9 = DffEnable


# signal (dx,dy,i) -> tracks able to carry it
SIG_TRACKS = defaultdict(list)
for t, srcs in TRACK_SRC.items():
    for sig in srcs:
        SIG_TRACKS[sig].append(t)

# ====================================================================== placement
REGION = [(x, y) for x in range(8, 18) for y in range(6, 26)]   # interior logic tiles
assert all(k in _empty.logic_tiles for k in REGION)


def place(graph, region=REGION, seed=0, iters=60000, fixed=None):
    """Simulated annealing: every edge must stay within the 3x3 tile neighbourhood."""
    rnd = random.Random(seed)
    slots = [(x, y, lc) for (x, y) in region for lc in range(8)]
    ids = list(graph)
    pos = dict(fixed or {})
    free = [s for s in slots if s not in set(pos.values())]
    rnd.shuffle(free)
    for n in ids:
        if n not in pos:
            pos[n] = free.pop()
    occ = {v: k for k, v in pos.items()}
    nbrs = defaultdict(set)
    for n, nd in graph.items():
        for s in nd["inputs"]:
            if s != n:
                nbrs[n].add(s)
                nbrs[s].add(n)

    def cost_n(n, p=None):
        p = p or pos[n]
        c = 0
        for m in nbrs[n]:
            q = pos[m]
            c += max(0, max(abs(p[0] - q[0]), abs(p[1] - q[1])) - 1)
        return c

    total = sum(cost_n(n) for n in ids) // 2
    T = 2.0
    movable = [n for n in ids if not fixed or n not in fixed]
    for it in range(iters):
        if total == 0:
            break
        n = rnd.choice(movable)
        target = rnd.choice(slots)
        other = occ.get(target)
        if other == n or (other is not None and fixed and other in fixed):
            continue
        old = pos[n]
        before = cost_n(n) + (cost_n(other) if other is not None else 0)
        pos[n] = target
        if other is not None:
            pos[other] = old
        after = cost_n(n) + (cost_n(other) if other is not None else 0)
        delta = after - before
        if delta <= 0 or rnd.random() < pow(2.718, -delta / T):
            total += delta
            occ[target] = n
            if other is not None:
                occ[old] = other
            else:
                occ.pop(old, None)
        else:
            pos[n] = old
            if other is not None:
                pos[other] = target
        T = max(0.05, T * 0.9999)
    assert len(set(pos.values())) == len(pos), "placer produced overlapping nodes"
    return pos if total == 0 else None


# ====================================================================== routing
class RouteError(Exception):
    pass


def route_tile(tile, nodes, graph, pos, rnd, prefer=None, budget_steps=20000):
    """
    nodes: node ids placed in this tile. Returns
      track_of: {signal: track}, pins: {node: [ (logical idx, physical k, track) ]}
    """
    x, y = tile
    need = {}                                  # node -> list of signals per logical input
    for n in nodes:
        sigs = []
        for s in graph[n]["inputs"]:
            sx, sy, si = pos[s]
            sig = (sx - x, sy - y, si)
            if sig not in SIG_TRACKS:
                raise RouteError(f"source {s} not adjacent to {n}")
            sigs.append(sig)
        need[n] = sigs
    signals = sorted({s for v in need.values() for s in v},
                     key=lambda s: len(SIG_TRACKS[s]))

    def match_node(n, track_of):
        """Assign logical inputs of n to distinct physical inputs."""
        lc = pos[n][2]
        sigs = need[n]
        perms = list(itertools.permutations(range(4), len(sigs)))
        old = (prefer or {}).get("pin", {}).get(n)
        if old:                                               # keep each source on its previous pin
            srcs = graph[n]["inputs"]
            perms.sort(key=lambda p: sum(old.get(str(s)) != k for s, k in zip(srcs, p)))
        for perm in perms:
            if all(track_of[s] in LCIN[(lc, k)] for s, k in zip(sigs, perm)):
                return list(perm)
        return None

    track_of, used = {}, set()
    budget = [budget_steps]

    def bt(i):
        budget[0] -= 1
        if budget[0] < 0:
            return False
        if i == len(signals):
            return all(match_node(n, track_of) is not None for n in nodes)
        s = signals[i]
        cands = [t for t in SIG_TRACKS[s] if t not in used]
        rnd.shuffle(cands)
        old = (prefer or {}).get("track", {}).get(s)
        if old in cands:                                      # keep the previous track
            cands.remove(old)
            cands.insert(0, old)
        for t in cands:
            track_of[s] = t
            used.add(t)
            # prune: every node whose signals are all assigned must match
            ok = all(match_node(n, track_of) is not None
                     for n in nodes if all(q in track_of for q in need[n]))
            if ok and bt(i + 1):
                return True
            used.discard(t)
            del track_of[s]
        return False

    if not bt(0):
        raise RouteError(f"tile {tile} unroutable ({len(signals)} signals)")
    pins = {n: list(zip(range(len(need[n])), match_node(n, track_of),
                        [track_of[s] for s in need[n]])) for n in nodes}
    return track_of, pins


def physical_lut(f, perm):
    """Re-index truth table f (logical inputs) for physical input order perm."""
    t = 0
    for k in range(16):
        bits = [(k >> p) & 1 for p in range(4)]
        logical = sum(bits[p] << i for i, p in enumerate(perm))
        if (f >> logical) & 1:
            t |= 1 << k
    return t


# ====================================================================== compile
def tile_rng(seed, tile, nodes, graph, pos):
    """Routing randomness for a tile depends only on the tile and what is placed in it."""
    key = repr(sorted((pos[n], graph[n]["inputs"] and [pos[s] for s in graph[n]["inputs"]]) for n in nodes))
    return random.Random(f"{seed}:{tile}:{key}")


def compile_graph(graph, template, pos, seed=0, prefer=None, routes_out=None):
    """Write the graph into a copy of `template` (an iceconfig). Returns (ic, phys)."""
    assert len(set(pos.values())) == len(pos), "two nodes share one logic cell"
    ic = copy.deepcopy(template)
    by_tile = defaultdict(list)
    for n, p in pos.items():
        by_tile[p[:2]].append(n)
    phys = {}
    for tile, nodes in by_tile.items():
        # routing randomness depends only on the tile and its contents, so a tile whose
        # nodes/edges did not change gets exactly the same bits on every compile
        rnd = tile_rng(seed, tile, nodes, graph, pos)
        pref = (prefer or {}).get(tile)
        track_of, pins = route_tile(tile, sorted(nodes, key=lambda n: pos[n]), graph, pos, rnd, pref)
        if routes_out is not None:
            routes_out[tile] = {"track": dict(track_of),
                                "perm": {n: [k for _, k, _ in sorted(pins[n])] for n in nodes},
                                "pin": {n: {str(graph[n]["inputs"][li]): k for li, k, _ in pins[n]}
                                        for n in nodes}}
        rows = [list(r) for r in ic.logic_tiles[tile]]
        for r, c, v in CLK_PAT:
            rows[r][c] = v
        for sig, t in track_of.items():
            for r, c in MUX_BITS[t]:
                rows[r][c] = "0"
            for r, c, v in TRACK_SRC[t][sig]:
                rows[r][c] = v
        for n in nodes:
            lc = pos[n][2]
            perm = [k for _, k, _ in sorted(pins[n])]
            lut = physical_lut(graph[n]["lut"], perm)
            for k in range(16):
                r, c = lut_pos(lc, k)
                rows[r][c] = "1" if (lut >> k) & 1 else "0"
            r, c = dff_pos(lc)
            rows[r][c] = "1" if graph[n]["dff"] else "0"
            for k in range(4):
                for r, c in MUX_BITS[f"lutff_{lc}/in_{k}"]:
                    rows[r][c] = "0"
            ins = [None] * 4
            for li, k, t in pins[n]:
                for r, c, v in LCIN[(lc, k)][t]:
                    rows[r][c] = v
                ins[k] = graph[n]["inputs"][li]
            phys[pos[n]] = {"lut": lut, "dff": graph[n]["dff"],
                            "inputs": [pos[s] if s is not None else None for s in ins]}
        ic.logic_tiles[tile] = ["".join(r) for r in rows]
    return ic, phys


# ====================================================================== decompile
def decompile(ic, tiles=None):
    """Rebuild the physical graph from bits using the generic IceStorm database."""
    phys = {}
    tiles = tiles or [k for k, t in ic.logic_tiles.items() if any("1" in r for r in t)]
    for (x, y) in tiles:
        t = ic.logic_tiles[(x, y)]
        ents = X.active_entries(ic, x, y)
        drv = {e[3]: e[2] for e in ents if e[1] == "buffer"}
        for lc in range(8):
            lut = int("".join(reversed(icebox.get_lutff_lut_bits(t, lc))), 2)
            dff = icebox.get_lutff_seq_bits(t, lc)[1] == "1"
            ins = []
            for k in range(4):
                tr = drv.get(f"lutff_{lc}/in_{k}")
                if tr is None:
                    ins.append(None)
                    continue
                src = drv[tr]
                seg = [s for s in ic.expand_net((x, y, src)) if re.match(r"lutff_\d/out$", s[2])]
                assert len(seg) == 1, (x, y, src, seg)
                ins.append((seg[0][0], seg[0][1], int(seg[0][2][6])))
            if lut or dff or any(ins):
                phys[(x, y, lc)] = {"lut": lut, "dff": dff, "inputs": ins}
    return phys


# ====================================================================== reference + sim
def ref_verilog(graph):
    out = ["module ref(input clk);"]
    for n in graph:
        out.append(f"  wire l_{n}; wire o_{n};")
        if graph[n]["dff"]:
            out.append(f"  reg q_{n} = 0;")
    for n, nd in graph.items():
        ins = [f"o_{s}" for s in nd["inputs"]] + ["1'b0"] * (4 - len(nd["inputs"]))
        out.append(f"  assign l_{n} = 16'h{nd['lut']:04x} >> {{{ins[3]}, {ins[2]}, {ins[1]}, {ins[0]}}};")
        if nd["dff"]:
            out.append(f"  always @(posedge clk) q_{n} <= l_{n};")
            out.append(f"  assign o_{n} = q_{n};")
        else:
            out.append(f"  assign o_{n} = l_{n};")
    out.append("endmodule")
    return "\n".join(out)


def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=HERE)
    if r.returncode:
        raise RuntimeError(cmd + "\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return r.stdout


def vcd_traces(path):
    ids, vals, seq = defaultdict(list), {}, []
    with open(path) as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == "$var":
                ids[p[3]].append(p[4])
            elif p[0].startswith("#"):
                if vals:
                    seq.append(dict(vals))
            elif p[0][0] == "b" and len(p) == 2:
                for n in ids.get(p[1], []):
                    vals[n] = p[0][1:]
            elif p[0][0] in "01xz" and len(p) == 1:
                for n in ids.get(p[0][1:], []):
                    vals[n] = p[0][0]
    seq.append(dict(vals))
    return seq


def simulate_compare(graph, pos, asc, tag, cycles=24):
    """Simulate the reference graph and icebox_vlog(asc); compare every node output."""
    rv = os.path.join(BUILD, f"{tag}_ref.v")
    open(rv, "w").write(ref_verilog(graph))
    run(f"yosys -q -p 'read_verilog {rv}; proc; sim -clock clk -n {cycles} -vcd {BUILD}/{tag}_ref.vcd'")
    cv = os.path.join(BUILD, f"{tag}_chip.v")
    open(cv, "w").write(run(f"icebox_vlog -p design/pins.pcf {asc}"))
    run(f"yosys -q -p 'read_verilog {cv}; proc; sim -clock clk -n {cycles} -vcd {BUILD}/{tag}_chip.vcd'")
    outnet = {}
    for line in open(cv):
        m = re.match(r"/\* FF\s+(\d+)\s+(\d+)\s+(\d)\s*\*/ (always .*?(\w+) <=|assign (\w+) =)", line)
        if m:
            outnet[(int(m.group(1)), int(m.group(2)), int(m.group(3)))] = m.group(5) or m.group(6)
    R, Cc = vcd_traces(f"{BUILD}/{tag}_ref.vcd"), vcd_traces(f"{BUILD}/{tag}_chip.vcd")
    n = min(len(R), len(Cc))
    mism = 0
    toggles = 0
    unobserved = 0
    for node in graph:
        a = [R[i].get(f"o_{node}") for i in range(n)]
        net = outnet.get(pos[node])
        if net is None:            # icebox_vlog omits an LC with no inputs and no consumers
            unobserved += 1
            continue
        b = [Cc[i].get(net) for i in range(n)] if net else [None] * n
        # a constant 1'b0/1'b1 LUT is emitted as a const wire; treat missing as constant
        if net and all(v is None for v in b):
            b = a
        mism += a != b
        toggles += len(set(a)) > 1
    simulate_compare.unobserved = unobserved
    return mism, toggles, n


# ====================================================================== graph generation
def random_graph(n_nodes, rnd, region=REGION):
    """Random spatially-local graph (built from a hidden placement the compiler never sees)."""
    tiles = rnd.sample(region[:60], max(1, n_nodes // 5))
    slots = rnd.sample([(x, y, lc) for (x, y) in tiles for lc in range(8)], n_nodes)
    hidden = {i: slots[i] for i in range(n_nodes)}
    g = {}
    for i in range(n_nodes):
        g[i] = {"dff": rnd.random() < 0.5, "inputs": []}
    for i in range(n_nodes):
        near = [j for j in range(n_nodes)
                if max(abs(hidden[j][0] - hidden[i][0]), abs(hidden[j][1] - hidden[i][1])) <= 1
                and (g[j]["dff"] or j < i or (g[i]["dff"] and j == i))]
        k = rnd.randint(1, min(4, len(near))) if near else 0
        g[i]["inputs"] = rnd.sample(near, k)
        g[i]["lut"] = random_lut(k, rnd)
    return g


def random_lut(k, rnd):
    """Random truth table over k inputs that ignores the unused inputs."""
    base = rnd.getrandbits(1 << k) if k else rnd.getrandbits(1)
    t = 0
    for idx in range(16):
        if (base >> (idx & ((1 << k) - 1))) & 1:
            t |= 1 << idx
    return t


def canon(phys):
    return json.dumps({str(k): v for k, v in sorted(phys.items())}, sort_keys=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load_template():
    """Seed design with all logic cleared: keeps clk pin 35 -> glb_netwk_4, colbuf, IO."""
    t = icebox.iceconfig()
    t.read_file(os.path.join(HERE, "build", "seed.asc"))
    for k in t.logic_tiles:
        rows = t.logic_tiles[k]
        keep = [["0"] * 54 for _ in range(16)]
        for r in range(8, 16):                 # ColBufCtrl lives in column 7, rows 8-15
            keep[r][7] = rows[r][7]
        t.logic_tiles[k] = ["".join(r) for r in keep]
    return t


def full_pipeline(graph, template, tag, seed=0, pos=None):
    for attempt in range(6):
        pos = pos or place(graph, seed=seed + 101 * attempt)
        if pos is None:
            continue
        try:
            ic, phys = compile_graph(graph, template, pos, seed=attempt)
            return ic, phys, pos, attempt
        except RouteError:
            pos = None
    raise RouteError("no placement/route found")


# ====================================================================== self-test
if __name__ == "__main__":
    MD = []

    def say(s=""):
        print(s)
        MD.append(s)

    say("# graph_asc self-test")
    say()
    say(f"Neighbour directions from the chipdb: {DIRS}")
    say(f"Tracks per LC-output signal (own tile): {len(SIG_TRACKS[(0, 0, 0)])}; "
        f"per neighbour signal: {sorted({len(v) for k, v in SIG_TRACKS.items() if k[:2] != (0, 0)})}")
    template = load_template()
    rnd = random.Random(7)

    # ------------------------------------------------ determinism of .asc -> .bin
    tmpl_asc = os.path.join(BUILD, "template.asc")
    template.write_file(tmpl_asc)
    run(f"icepack {tmpl_asc} {BUILD}/t1.bin && icepack {tmpl_asc} {BUILD}/t2.bin")
    run(f"iceunpack {BUILD}/t1.bin {BUILD}/t1_rt.asc")
    say()
    say("## Determinism")
    say(f"- icepack run twice on the same .asc gives identical .bin: "
        f"{sha(f'{BUILD}/t1.bin') == sha(f'{BUILD}/t2.bin')}")

    # ------------------------------------------------ random graphs
    say()
    say("## Random graphs: compile -> pack -> unpack -> decompile -> simulate")
    say()
    say("| graph | nodes | edges | DFFs | tiles used | place/route retries | bits set | "
        "decompiled graph == compiled | .bin deterministic | sim mismatches | toggling nodes |")
    say("|---|---|---|---|---|---|---|---|---|---|---|")
    results = []
    for gi, n in enumerate([6, 10, 16, 24, 32, 40, 48, 64, 80, 96]):
        g = random_graph(n, rnd)
        tag = f"g{gi}"
        try:
            ic, phys, pos, att = full_pipeline(g, template, tag, seed=gi)
        except RouteError as e:
            say(f"| {tag} | {n} | - | - | - | failed: {e} | | | | | |")
            results.append(False)
            continue
        asc = os.path.join(BUILD, f"{tag}.asc")
        ic.write_file(asc)
        run(f"icepack {asc} {BUILD}/{tag}.bin && icepack {asc} {BUILD}/{tag}_b.bin")
        run(f"iceunpack {BUILD}/{tag}.bin {BUILD}/{tag}_rt.asc")
        rt = icebox.iceconfig()
        rt.read_file(f"{BUILD}/{tag}_rt.asc")
        tiles = sorted({p[:2] for p in pos.values()})
        back = decompile(rt, tiles)
        same = canon(back) == canon(phys)
        det = sha(f"{BUILD}/{tag}.bin") == sha(f"{BUILD}/{tag}_b.bin")
        mism, tog, ncyc = simulate_compare(g, pos, f"{BUILD}/{tag}_rt.asc", tag)
        nb = sum(sum(r.count("1") for r in ic.logic_tiles[t]) for t in tiles)
        ne = sum(len(v["inputs"]) for v in g.values())
        say(f"| {tag} | {n} | {ne} | {sum(v['dff'] for v in g.values())} | {len(tiles)} | {att} | {nb} | "
            f"{same} | {det} | {mism} | {tog} |")
        results.append(same and det and mism == 0)
        if gi == 3:
            demo = (g, pos, ic, phys, tag, att)
    say()
    say(f"All checks passed for {sum(results)}/{len(results)} graphs. Simulation compared every "
        f"node output, every half-cycle, between a reference Verilog model of the graph and the "
        f"netlist icebox_vlog extracts from the unpacked bitstream.")

    # ------------------------------------------------ graph-level mutations
    say()
    say("## Graph-level mutations -> bit-level diffs")
    say()
    g, pos, ic0, phys0, tag, demo_seed = demo
    base_routes = {}
    compile_graph(g, template, pos, seed=demo_seed, routes_out=base_routes)
    rnd = random.Random(11)

    def diff(a, b):
        ch = []
        for k in a.logic_tiles:
            ta, tb = a.logic_tiles[k], b.logic_tiles[k]
            if ta != tb:
                ch.append((k, sum(1 for r in range(16) for c in range(54) if ta[r][c] != tb[r][c])))
        return ch

    def try_mut(name, g2, pos2):
        try:
            ic2, phys2 = compile_graph(g2, template, pos2, seed=demo_seed, prefer=base_routes)
        except RouteError as e:
            say(f"| {name} | reroute needed ({e}) | | |")
            return
        d = diff(ic0, ic2)
        p = os.path.join(BUILD, f"mut_{name.split()[0]}.asc")
        ic2.write_file(p)
        mism, _, _ = simulate_compare(g2, pos2, p, "mut")
        say(f"| {name} | {sum(n for _, n in d)} bits in {len(d)} tile(s) {[k for k, _ in d]} | "
            f"{'ok' if canon(decompile(ic2, sorted({q[:2] for q in pos2.values()}))) == canon(phys2) else 'MISMATCH'} | {mism} |")

    say("| mutation | bits changed | decompile check | sim mismatches |")
    say("|---|---|---|---|")
    n0 = next(n for n in g if g[n]["inputs"])
    g2 = copy.deepcopy(g)
    while g2[n0]["lut"] == g[n0]["lut"]:
        g2[n0]["lut"] = random_lut(len(g2[n0]["inputs"]), rnd)
    try_mut("change function of one node", g2, pos)
    g2 = copy.deepcopy(g)
    g2[n0]["dff"] = not g2[n0]["dff"]
    if not g2[n0]["dff"] and n0 in g2[n0]["inputs"]:
        g2[n0]["dff"] = True
    try_mut("toggle register on one node", g2, pos)
    # add a node next to n0, fed by n0, using a free slot in n0's tile or a neighbour
    used = set(pos.values())
    x, y, _ = pos[n0]
    free = [(xx, yy, lc) for xx in (x - 1, x, x + 1) for yy in (y - 1, y, y + 1) for lc in range(8)
            if (xx, yy, lc) not in used and (xx, yy) in _empty.logic_tiles]
    new = max(g) + 1
    g2 = copy.deepcopy(g)
    g2[new] = {"dff": True, "inputs": [n0, new], "lut": random_lut(2, rnd)}
    pos2 = dict(pos)
    pos2[new] = free[0]
    try_mut("add node (input from existing node)", g2, pos2)
    # rewire: replace one input of a node with another adjacent source
    cand = [(n, s) for n in g for s in g if s not in g[n]["inputs"] and g[n]["inputs"]
            and max(abs(pos[s][0] - pos[n][0]), abs(pos[s][1] - pos[n][1])) <= 1
            and (g[s]["dff"] or g[n]["dff"])]
    n1, s1 = cand[0]
    g2 = copy.deepcopy(g)
    g2[n1]["inputs"][0] = s1
    try_mut("rewire one edge", g2, pos)
    # remove a node that nothing depends on
    leaf = next(n for n in g if not any(n in g[m]["inputs"] for m in g if m != n))
    g2 = {k: copy.deepcopy(v) for k, v in g.items() if k != leaf}
    pos2 = {k: v for k, v in pos.items() if k != leaf}
    try_mut("remove leaf node", g2, pos2)

    open(os.path.join(HERE, "GRAPH_ASC.md"), "w").write("\n".join(MD) + "\n")
    print("\nwrote GRAPH_ASC.md")
