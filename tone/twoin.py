#!/usr/bin/env python3
"""
Mode 1 (docs/13): two-input nodes with a per-node choice of inputs, square NEWS grid, FULL FABRIC.
Design and test plan: docs/15_TWO_INPUT_FULL_FABRIC.md.

Grid: W x H nodes = every logic column (x 1-5, 7-18, 20-24 -> u 0..21) x rows y 1-30 (v 0..29), one node
per tile on LC `node_lc` (default 0 = layer 0). Dead-end edges read `edge_const` (0).
RAM-column crossings ((5,y)<->(7,y), (18,y)<->(20,y)) use FIXED span paths (PathFinder, horizontal wires of
the row) that end on reserved local tracks in the destination tile.
I/O: pin 26 -> input buffer LC (`buf_lc`) in the input node's tile -> that node's N face (top edge);
output node's LC -> pin 27 (span route).

Genome per node (9 bits): A (2 bits, 0..3 = N,S,E,W), B (2 bits), f (4 bits: output = f[a + 2b]),
reg (1 bit, F registered on the global clock; clocked runs only). A == B -> a one-input node (f over (a,a)).
Per candidate only LUT/DFF bits, LC input-pin muxes and neighbour-local track muxes change; the
assignment for every (A, B) of every node is precomputed (16 combinations) so building is fast.
"""
import copy
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import graph_asc as G        # noqa: E402
import span_route as S       # noqa: E402
import designs as D          # noqa: E402
import grid_study as GS      # noqa: E402

icebox = G.icebox
DIRS = "NSEW"
DV = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
BITS_PER_NODE = 9
OUT_DIR = os.path.join(ROOT, "build", "twoin")
COLS = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24]


class Config:
    def __init__(self, cols=None, y0=1, H=30, node_lc=0, buf_lc=7, in_x=15, out_x=18, edge_const=0,
                 rows=None, in_node=None, out_node=None, clamp_input=False):
        """cols/rows: physical x / y of logical column u / row v (default: rows y0..y0+H-1 upward).
        in_node/out_node: logical nodes (default: top-row nodes at x = in_x / out_x).
        clamp_input: the input node's output IS the input bit (its genome is ignored) — the fabric
        contract's clamped input tile (docs/17)."""
        self.cols = list(cols or COLS)
        self.rows = list(rows) if rows is not None else [y0 + v for v in range(H)]
        self.W, self.H, self.y0 = len(self.cols), len(self.rows), y0
        self.node_lc, self.buf_lc, self.edge_const = node_lc, buf_lc, edge_const
        self.in_node = tuple(in_node) if in_node is not None else (self.cols.index(in_x), self.H - 1)
        self.out_node = tuple(out_node) if out_node is not None else (self.cols.index(out_x), self.H - 1)
        self.clamp_input = clamp_input
        assert buf_lc != node_lc

    def tile(self, u, v):
        return (self.cols[u], self.rows[v])

    def name(self):
        return f"twoin{self.W}x{self.H}_lc{self.node_lc}_e{self.edge_const}"


# ------------------------------------------------------------------ genome
def decode(genome, cfg):
    assert len(genome) == cfg.W * cfg.H * BITS_PER_NODE
    nodes, i = {}, 0
    for v in range(cfg.H):
        for u in range(cfg.W):
            b = genome[i:i + BITS_PER_NODE]
            i += BITS_PER_NODE
            nodes[(u, v)] = {"A": b[0] * 2 + b[1], "B": b[2] * 2 + b[3],
                             "f": b[4] | b[5] << 1 | b[6] << 2 | b[7] << 3, "reg": b[8]}
    return nodes


def encode(cfg, nodes):
    g = []
    for v in range(cfg.H):
        for u in range(cfg.W):
            n = nodes[(u, v)]
            g += [n["A"] >> 1 & 1, n["A"] & 1, n["B"] >> 1 & 1, n["B"] & 1,
                  n["f"] & 1, n["f"] >> 1 & 1, n["f"] >> 2 & 1, n["f"] >> 3 & 1, n["reg"]]
    return g


def random_genome(cfg, rnd):
    return [rnd.randint(0, 1) for _ in range(cfg.W * cfg.H * BITS_PER_NODE)]


def node_value(n, a, b):
    return (n["f"] >> (a + 2 * b)) & 1


# ------------------------------------------------------------------ sources of each node's faces
def face_sources(cfg, u, v):
    """dir -> ('node', (nu, nv)) | ('input', None) | None (dead end)."""
    out = {}
    for d, (du, dv) in DV.items():
        nu, nv = u + du, v + dv
        out[d] = ("node", (nu, nv)) if 0 <= nu < cfg.W and 0 <= nv < cfg.H else None
    if (u, v) == cfg.in_node:
        out[input_face(cfg)] = ("input", None)
    return out


def input_face(cfg):
    """The input node's face that has no neighbour (N on the top edge in the default layout)."""
    u, v = cfg.in_node
    for d in "NSEW":
        du, dv = DV[d]
        if not (0 <= u + du < cfg.W and 0 <= v + dv < cfg.H):
            return d
    raise ValueError("input node must be on the grid edge")


def crossings(cfg):
    """[(src_tile, dst_tile, dst_node, dir_at_dst)] for every RAM-column crossing."""
    out = []
    for v in range(cfg.H):
        for u in range(cfg.W - 1):
            a, b = cfg.tile(u, v), cfg.tile(u + 1, v)
            if b[0] - a[0] > 1:
                out.append((a, b, (u + 1, v), "W"))        # E-going: dst reads its W face
                out.append((b, a, (u, v), "E"))            # W-going: dst reads its E face
    return out


# ------------------------------------------------------------------ template
def route_crossings(cfg, ic, log=print):
    """Fixed span paths for all crossings. Returns {(dst_node, dir): track} and the list of switches."""
    lc = cfg.node_lc
    reserved_local = {f"local_g{g}_{lc}" for g in range(4)}         # neighbour tracks of the node layer
    bylane = defaultdict(list)
    for src, dst, dnode, d in crossings(cfg):
        bylane[dst[1]].append((src, dst, dnode, d))
    fixed, switches = {}, []
    for y, items in sorted(bylane.items()):
        adj = GS.row_graph(y, 1, 24)
        blocked = {GS.net_id(t[0], t[1], tr) for (_, t, _, _) in items for tr in reserved_local}
        blocked |= {GS.net_id(t[0], t[1], f"local_g{g}_{cfg.buf_lc}") for (_, t, _, _) in items for g in range(4)}
        sig = []
        for src, dst, dnode, d in items:
            tg = [GS.net_id(dst[0], dst[1], f"local_g{g}_{i}") for g in range(4) for i in range(8)
                  if f"local_g{g}_{i}" not in reserved_local and i != cfg.buf_lc]
            sig.append((GS.net_id(src[0], src[1], f"lutff_{lc}/out"), tg))
        r = GS.pathfinder(adj, sig, blocked)
        if r is None:
            raise RuntimeError(f"row {y}: crossing routing failed")
        for (src, dst, dnode, d), (nets, steps) in zip(items, r):
            last = steps[-1]
            assert last[4].startswith("local_g") and (last[0], last[1]) == dst, last
            fixed[(dnode, d)] = last[4]
            for (x, yy, kind, s_, d_) in steps:
                ents = [e for e in ic.tile_db(x, yy) if e[1] == kind and
                        ((e[2], e[3]) == (s_, d_) or (kind == "routing" and (e[2], e[3]) == (d_, s_)))]
                assert ents, (x, yy, kind, s_, d_)
                rows = S.X.tile_dict(ic, x, yy)
                rows[(x, yy)] = D.P.setbits(rows[(x, yy)], ents[0][0])
                switches.append((x, yy, ents[0]))
    log(f"crossings: {len(fixed)} fixed span paths, {len(switches)} switches")
    return fixed, switches


def solve_combo(cfg, srcspec, A, B, fixed_track, avoid=frozenset()):
    """srcspec: dir -> ('local', (dx,dy,lc)) | ('fixed', track) | None. Returns ({dir: (pin, track, sig)}) or None."""
    need = [d for d in dict.fromkeys([DIRS[A], DIRS[B]]) if srcspec[d] is not None]
    lc = cfg.node_lc
    best = None

    def bt(i, used_p, used_t, acc):
        nonlocal best
        if best is not None:
            return
        if i == len(need):
            best = dict(acc)
            return
        d = need[i]
        kind, val = srcspec[d]
        opts = G.SIG_TRACKS[val] if kind == "local" else [val]
        for p in range(4):
            if p in used_p:
                continue
            for t in opts:
                if t not in G.LCIN[(lc, p)] or t in used_t or (kind == "local" and t in avoid):
                    continue
                acc[d] = (p, t, val if kind == "local" else ("fixed", t))
                bt(i + 1, used_p | {p}, used_t | {t}, acc)
                del acc[d]
    bt(0, frozenset(), frozenset(), {})
    return best


def build_template(cfg, log=print):
    os.makedirs(OUT_DIR, exist_ok=True)
    S.OUT = OUT_DIR
    ic = D.tone_template(D.learn_input_io_bits())
    # clock select in every node tile (DFF option)
    for u in range(cfg.W):
        for v in range(cfg.H):
            t = cfg.tile(u, v)
            rows = [list(r) for r in ic.logic_tiles[t]]
            for r, c, val in G.CLK_PAT:
                rows[r][c] = val
            ic.logic_tiles[t] = ["".join(r) for r in rows]
    fixed, switches = route_crossings(cfg, ic, log)
    # IO routes (after the crossings, before the per-node tables): their local tracks are reserved
    bx, by = cfg.tile(*cfg.in_node)
    k, in_path = D.route_from_pin(ic, D.IN_LOC, (bx, by, cfg.buf_lc))
    ox, oy = cfg.tile(*cfg.out_node)
    out_path = S.route_to_pin(ic, (ox, oy, cfg.node_lc), S.PIN_LOC[D.OUT_PIN])
    io_tracks = defaultdict(set)
    for (x, y, e) in list(in_path) + list(out_path):
        for name in (e[2], e[3]):
            if name.startswith("local_g"):
                io_tracks[(x, y)].add(name)
    # per-node, per-(A,B) local assignments
    combos = {}
    for u in range(cfg.W):
        for v in range(cfg.H):
            x, y = cfg.tile(u, v)
            spec = {}
            for d, s in face_sources(cfg, u, v).items():
                if s is None:
                    spec[d] = None
                elif s[0] == "input":
                    spec[d] = ("local", (0, 0, cfg.buf_lc))
                elif ((u, v), d) in fixed:
                    spec[d] = ("fixed", fixed[((u, v), d)])
                else:
                    nx, ny = cfg.tile(*s[1])
                    spec[d] = ("local", (nx - x, ny - y, cfg.node_lc))
            table = {}
            for A in range(4):
                for B in range(4):
                    sol = solve_combo(cfg, spec, A, B, fixed, avoid=frozenset(io_tracks.get((x, y), ())))
                    if sol is None:
                        raise RuntimeError(f"node {(u, v)} combo {(A, B)} unroutable")
                    table[(A, B)] = sol
            combos[(u, v)] = table
    log(f"template {cfg.name()}: {cfg.W * cfg.H} nodes, 16 combos each routable; input pin 26 -> "
        f"LC{cfg.buf_lc}@({bx},{by}) in_{k} ({len(in_path)} sw); output LC{cfg.node_lc}@({ox},{oy}) -> pin 27 "
        f"({len(out_path)} sw)")
    return {"ic": ic, "fixed": fixed, "switches": switches, "combos": combos, "in_k": k,
            "in_path": in_path, "out_path": out_path, "io_tracks": {t: sorted(v) for t, v in io_tracks.items()}}


def effective_nodes(cfg, genome):
    nodes = decode(genome, cfg)
    if cfg.clamp_input:
        d = DIRS.index(input_face(cfg))
        nodes[cfg.in_node] = {"A": d, "B": d, "f": BUF, "reg": 0}
    return nodes


def apply_genome(tmpl, cfg, genome, clocked):
    """Copy of the template with node LUT/DFF bits, pin muxes and neighbour track muxes for this genome.
    Returns (ic, phys) with phys[(x,y,lc)] = {'lut','dff','inputs': [source per pin]}."""
    ic = copy.deepcopy(tmpl["ic"])
    nodes = effective_nodes(cfg, genome)
    lc = cfg.node_lc
    phys = {}
    for (u, v), n in nodes.items():
        t = cfg.tile(u, v)
        rows = [list(r) for r in ic.logic_tiles[t]]
        sol = tmpl["combos"][(u, v)][(n["A"], n["B"])]
        for k in range(4):                                   # clear this LC's pin muxes
            for r, c in G.MUX_BITS[f"lutff_{lc}/in_{k}"]:
                rows[r][c] = "0"
        keep = set(tmpl.get("io_tracks", {}).get(t, ()))
        for g_ in range(4):                                  # clear the node layer's neighbour tracks
            if f"local_g{g_}_{lc}" in keep:                  # (except tracks of the IO routes)
                continue
            for r, c in G.MUX_BITS[f"local_g{g_}_{lc}"]:
                rows[r][c] = "0"
        pins = {}
        ins = [None] * 4
        for d, (p, tr, sig) in sol.items():
            if not (isinstance(sig, tuple) and sig and sig[0] == "fixed"):
                for r, c, val in G.TRACK_SRC[tr][sig]:
                    rows[r][c] = val
                ins[p] = (t[0] + sig[0], t[1] + sig[1], sig[2])
            else:
                ins[p] = "span"
            for r, c, val in G.LCIN[(lc, p)][tr]:
                rows[r][c] = val
            pins[d] = p
        faces = face_sources(cfg, u, v)
        A, B = DIRS[n["A"]], DIRS[n["B"]]
        table = 0
        for k in range(16):
            def val(d):
                if faces[d] is None:
                    return cfg.edge_const
                return (k >> pins[d]) & 1
            if node_value(n, val(A), val(B)):
                table |= 1 << k
        for k in range(16):
            r, c = G.lut_pos(lc, k)
            rows[r][c] = "1" if (table >> k) & 1 else "0"
        r, c = G.dff_pos(lc)
        dff = bool(n["reg"]) and clocked
        rows[r][c] = "1" if dff else "0"
        phys[(t[0], t[1], lc)] = {"lut": table, "dff": dff, "inputs": ins}
        if (u, v) == cfg.in_node:
            bl = cfg.buf_lc
            tb = sum(1 << kk for kk in range(16) if (kk >> tmpl["in_k"]) & 1)
            for kk in range(16):
                r, c = G.lut_pos(bl, kk)
                rows[r][c] = "1" if (tb >> kk) & 1 else "0"
            phys[(t[0], t[1], bl)] = {"lut": tb, "dff": False, "inputs": None}
        ic.logic_tiles[t] = ["".join(r) for r in rows]
    return ic, phys


def write_bin(ic, path_noext):
    asc = path_noext + ".asc"
    ic.write_file(asc)
    lines = open(asc).read().splitlines()
    if len(lines) < 2 or lines[1] != ".comment":
        open(asc, "w").write("\n".join([lines[0], ".comment"] + lines[1:]) + "\n")
    G.run(f"icepack {asc} {path_noext}.bin")
    return path_noext + ".bin"


# ------------------------------------------------------------------ node-level model
def simulate_nodes(cfg, genome, tone, clocked, settle_iters=400):
    """Cycle model; returns (pin-27 trace, converged). Registered nodes start at 0."""
    nodes = effective_nodes(cfg, genome)
    regs = {p: 0 for p, n in nodes.items() if n["reg"] and clocked}
    val = {p: 0 for p in nodes}
    faces = {p: face_sources(cfg, *p) for p in nodes}
    trace, conv = [], True

    def inputs(p, cyc):
        n, fs = nodes[p], faces[p]
        def get(d):
            s = fs[d]
            if s is None:
                return cfg.edge_const
            if s[0] == "input":
                return tone[cyc]
            return val[s[1]]
        return get(DIRS[n["A"]]), get(DIRS[n["B"]])

    for cyc in range(len(tone)):
        for _ in range(settle_iters):
            changed = False
            for p, n in nodes.items():
                nv = regs[p] if p in regs else node_value(n, *inputs(p, cyc))
                if nv != val[p]:
                    val[p], changed = nv, True
            if not changed:
                break
        else:
            conv = False
        trace.append(val[cfg.out_node])
        newregs = {p: node_value(nodes[p], *inputs(p, cyc)) for p in regs}
        regs.update(newregs)
    return trace, conv


# ------------------------------------------------------------------ test genomes
def uniform(cfg, A, B, f=None, rnd=None, reg=0):
    nodes = {}
    for u in range(cfg.W):
        for v in range(cfg.H):
            nodes[(u, v)] = {"A": DIRS.index(A), "B": DIRS.index(B),
                             "f": f if f is not None else rnd.randrange(16), "reg": reg}
    return nodes


def dag_genome(cfg, rnd, family="WS", reg_prob=0.0):
    """Loop-free random genome: every node reads only from W and S (or E and N) neighbours."""
    A, B = family[0], family[1]
    nodes = uniform(cfg, A, B, rnd=rnd)
    for n in nodes.values():
        n["reg"] = int(rnd.random() < reg_prob)
    return encode(cfg, nodes)


def wn_genome(cfg, rnd, reg_prob=0.0, chain_reg=False):
    """Loop-free genome whose output depends on the input: every node reads W and N (flow east/south),
    random propagating functions, and an XOR chain on the top row from the input node to the output node."""
    nodes = uniform(cfg, "W", "N", rnd=rnd)
    for n in nodes.values():
        n["f"] = rnd.choice([0b0110, 0b1001, 0b1010, 0b1100, 0b0101, 0b1110, 0b1000])
        n["reg"] = int(rnd.random() < reg_prob)
    iu, ou, top = cfg.in_node[0], cfg.out_node[0], cfg.H - 1
    for u in range(iu, ou + 1):
        nodes[(u, top)].update({"f": 0b0110, "reg": int(chain_reg and u == iu + 1)})
    return encode(cfg, nodes)


def crossing_genome(cfg):
    """Every crossing destination node reads its crossing face as A (random elsewhere is not needed):
    lets the tracer check all RAM-column span paths at once."""
    nodes = {(u, v): {"A": 0, "B": 1, "f": 0b0110, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    for src, dst, dnode, d in crossings(cfg):
        n = nodes[dnode]
        if n.get("_set"):
            n["B"] = DIRS.index(d)            # node with crossings on both sides (none in this layout)
        else:
            n["A"] = DIRS.index(d)
            n["B"] = DIRS.index("N" if d != "N" else "S")
            n["_set"] = True
    for n in nodes.values():
        n.pop("_set", None)
    return encode(cfg, nodes)


GENOME_BITS = BITS_PER_NODE
BUF = 0b1010      # f = a  (output = input A)
INV = 0b0101      # f = not a


def path_genome(cfg, path, f_first=BUF):
    """path: list of nodes from the input node to the output node, each adjacent to the previous.
    Each node on the path reads the previous node (A = B = that direction) and buffers it; everything
    else is constant 0. The first node reads the input on its N face."""
    nodes = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    prev = None
    for p in path:
        if prev is None:
            d = "N"
        else:
            dd = (prev[0] - p[0], prev[1] - p[1])
            d = {v: k for k, v in DV.items()}[dd]
        nodes[p] = {"A": DIRS.index(d), "B": DIRS.index(d), "f": f_first if prev is None else BUF, "reg": 0}
        prev = p
    assert path[0] == cfg.in_node and path[-1] == cfg.out_node
    return encode(cfg, nodes)


def serpentine(cfg, phase=0):
    """Snake path input -> every row (crossing both RAM columns in each row) -> output.
    Lane u = W-1 is the return column. phase 0: west along the top row from the input to u=0, then rows
    H-2..0 over u 0..W-2 starting eastward, then east to u=W-1, climb to the top row, west to the output.
    phase 1: rows H-3..1 starting eastward (opposite row parity to phase 0), entered via column 0, so the
    two phases traverse rows 1..H-3 in opposite directions (every crossing of those rows in both
    directions); rows 0 and H-2 only eastward, top row only westward."""
    W, H = cfg.W, cfg.H
    iu, iv = cfg.in_node
    ou, ov = cfg.out_node
    assert iv == ov == H - 1 and iu < ou
    path = [(u, H - 1) for u in range(iu, -1, -1)]           # top row, westward
    first, last = (H - 2, 0) if phase == 0 else (H - 3, 1)
    if phase == 1:
        path.append((0, H - 2))                               # pass down column 0 through row H-2
    u = 0
    for v in range(first, last - 1, -1):
        path.append((u, v)) if (u, v) not in path else None
        rng = range(1, W - 1) if u == 0 else range(W - 3, -1, -1)
        for uu in rng:
            path.append((uu, v))
        u = W - 2 if u == 0 else 0
    assert u == W - 2, "row count parity"
    v = last
    if phase == 1:
        path.append((W - 2, 0))                               # down to the bottom row
        v = 0
    path.append((W - 1, v))
    for vv in range(v + 1, H):
        path.append((W - 1, vv))                              # return lane
    for uu in range(W - 2, ou - 1, -1):
        path.append((uu, H - 1))                              # top row westward to the output
    assert len(path) == len(set(path)), "path revisits a node"
    for a, b in zip(path, path[1:]):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1, (a, b)
    return path
