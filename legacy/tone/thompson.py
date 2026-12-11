#!/usr/bin/env python3
"""
Mode 5 (docs/13): Thompson-cell grid for the tone task. Stage 7 configuration (docs/07, 2026-11-29):
10 x 10 cells, one cell per logic tile at x 9-18, y 21-30 (top-right of the center island), dead-end
edges reading 0, input pin 26 -> N face of a top-edge cell, output = top-right cell's N-out -> pin 27.

Cell = 5 LCs (roles below): F (function unit) + N/S/E/W-out (output multiplexers).
Genome per cell, Thompson-level (18 bits, the XC6200 cell restricted to nearest neighbours) + 1:
  x1, x2, x3 : 2 bits each, source of the function-unit inputs, 0..3 = N, S, E, W arriving signal
  y2, y3     : 2 bits each, 0 = X2 (X3), 1 = NOT X2 (X3), 2 = constant 0, 3 = constant 1
               F = Y2 if X1 else Y3   (XC6200: X1 drives the 2:1 multiplexer; any 2-input function)
  oN, oS, oE, oW : 2 bits each, 0 = F, 1..3 = the arriving signal of the other faces in N,S,E,W order
               (an output never takes the signal from the side it drives); output = selection XOR INV
  reg        : 1 bit, F registered on the global clock (used in clocked runs only; forced 0 clockless)
Arriving signals: a cell's N input is the north neighbour's S-out, etc. Missing neighbours = 0.
INV (template option, default True): Thompson's paper says the output multiplexer connects its input
"via an inversion"; the XC6200 data sheet says most routing multiplexers invert.

Routing (tracks, pins, IO) is fixed in a template built once; a candidate only changes LUT/DFF bits.
"""
import copy
import json
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import graph_asc as G        # noqa: E402
import pulse_test as P       # noqa: E402
import span_route as S       # noqa: E402
import designs as D          # noqa: E402

icebox = G.icebox
X = S.X
DIRS = "NSEW"
DV = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
PIN = {"N": 0, "S": 1, "E": 2, "W": 3}
BITS_PER_CELL = 19
GENOME_BITS = BITS_PER_CELL
OUT_DIR = os.path.join(ROOT, "build", "thompson")


class Config:
    def __init__(self, W=10, H=10, x0=9, y0=21, roles=(0, 1, 2, 3, 4), buf_lc=6, in_u=6,
                 inv=True, edge_const=0):
        self.W, self.H, self.x0, self.y0 = W, H, x0, y0
        self.lc = dict(zip("FNSEW", roles))
        self.buf_lc = buf_lc            # spare LC in the input cell's tile: input buffer from pin 26
        self.in_cell = (in_u, H - 1)    # input enters this top-edge cell's N face
        self.out_cell = (W - 1, H - 1)  # its N-out drives pin 27
        self.inv = int(inv)
        self.edge_const = edge_const
        assert buf_lc not in roles

    def tile(self, u, v):
        return (self.x0 + u, self.y0 + v)

    def name(self):
        return f"th{self.W}x{self.H}_inv{self.inv}_e{self.edge_const}"


# ------------------------------------------------------------------ genome
def decode(genome, cfg):
    """genome: sequence of 0/1 of length W*H*19 -> {(u,v): dict}"""
    assert len(genome) == cfg.W * cfg.H * BITS_PER_CELL
    cells = {}
    i = 0
    for v in range(cfg.H):
        for u in range(cfg.W):          # raster: left to right, bottom to top (as Thompson)
            b = genome[i:i + BITS_PER_CELL]
            i += BITS_PER_CELL
            f2 = lambda j: b[j] * 2 + b[j + 1]
            cells[(u, v)] = {"x1": f2(0), "x2": f2(2), "x3": f2(4), "y2": f2(6), "y3": f2(8),
                             "o": {d: f2(10 + 2 * k) for k, d in enumerate(DIRS)}, "reg": b[18]}
    return cells


def random_genome(cfg, rnd):
    return [rnd.randint(0, 1) for _ in range(cfg.W * cfg.H * BITS_PER_CELL)]


def encode_cell(x1=0, x2=0, x3=0, y2=2, y3=2, o=None, reg=0):
    o = o or {d: 0 for d in DIRS}
    bits = []
    for val in (x1, x2, x3, y2, y3, o["N"], o["S"], o["E"], o["W"]):
        bits += [val >> 1 & 1, val & 1]
    return bits + [reg]


def func_unit(c, a):
    """a: {dir: bit} arriving values -> F (combinational part)."""
    srcs = [a[DIRS[c["x1"]]], a[DIRS[c["x2"]]], a[DIRS[c["x3"]]]]
    def y(code, xv):
        return (xv, 1 - xv, 0, 1)[code]
    return y(c["y2"], srcs[1]) if srcs[0] else y(c["y3"], srcs[2])


def out_value(c, X_, fval, a, inv):
    sel = c["o"][X_]
    others = [d for d in DIRS if d != X_]
    v = fval if sel == 0 else a[others[sel - 1]]
    return v ^ inv


def connected_faces(cfg, u, v):
    """faces that have a source: neighbour cell, or the input buffer for the input cell's N face."""
    faces = {}
    for d, (du, dv) in DV.items():
        nu, nv = u + du, v + dv
        if 0 <= nu < cfg.W and 0 <= nv < cfg.H:
            faces[d] = ("cell", (nu, nv))
    if (u, v) == cfg.in_cell:
        faces["N"] = ("input", None)
    return faces


def cell_luts(c, faces, cfg, clocked):
    """LUT tables (16-bit) for the F LC and the 4 output LCs of one cell + F's dff flag."""
    ec = cfg.edge_const
    def arriving(k):
        return {d: ((k >> PIN[d]) & 1) if d in faces else ec for d in DIRS}
    lf = sum(1 << k for k in range(16) if func_unit(c, arriving(k)))
    luts = {"F": lf}
    for Xd in DIRS:
        t = 0
        for k in range(16):
            a = arriving(k)
            fval = (k >> PIN[Xd]) & 1          # pin of the driven side carries F
            if out_value(c, Xd, fval, a, cfg.inv):
                t |= 1 << k
        luts[Xd] = t
    return luts, bool(c["reg"]) and clocked


# ------------------------------------------------------------------ fixed routing template
def tile_requirements(cfg, u, v):
    """[(lc, pin, src)] for one cell's tile; src = (dx, dy, lc) of the driving LC."""
    L = cfg.lc
    faces = connected_faces(cfg, u, v)
    x, y = cfg.tile(u, v)
    reqs = []
    def src_of(d):
        kind, nb = faces[d]
        if kind == "input":
            return (0, 0, cfg.buf_lc)
        nx, ny = cfg.tile(*nb)
        return (nx - x, ny - y, L[OPP[d]])     # neighbour's output that faces us
    for d in faces:
        reqs.append((L["F"], PIN[d], src_of(d)))
    for Xd in DIRS:
        reqs.append((L[Xd], PIN[Xd], (0, 0, L["F"])))
        for d in faces:
            if d != Xd:
                reqs.append((L[Xd], PIN[d], src_of(d)))
    return reqs


def solve_tracks(reqs):
    """Assign a local track to every (lc, pin, src). Returns {(lc, pin): (track, src)} or None."""
    order = sorted(reqs, key=lambda r: len([t for t in G.SIG_TRACKS[r[2]] if t in G.LCIN[(r[0], r[1])]]))
    used, out = {}, {}
    def bt(i):
        if i == len(order):
            return True
        lc, pin, src = order[i]
        for t in G.SIG_TRACKS[src]:
            if t not in G.LCIN[(lc, pin)] or (t in used and used[t] != src):
                continue
            new = t not in used
            used[t] = src
            out[(lc, pin)] = (t, src)
            if bt(i + 1):
                return True
            if new:
                del used[t]
        return False
    return dict(out) if bt(0) else None


def build_template(cfg, log=print):
    """Build the fixed template (routing + IO); returns dict with ic, routing table, input pin k."""
    os.makedirs(OUT_DIR, exist_ok=True)
    S.OUT = OUT_DIR
    in_bits = D.learn_input_io_bits()
    ic = D.tone_template(in_bits)
    routing = {}
    for u in range(cfg.W):
        for v in range(cfg.H):
            t = cfg.tile(u, v)
            sol = solve_tracks(tile_requirements(cfg, u, v))
            if sol is None:
                raise RuntimeError(f"tile {t}: local routing failed")
            routing[t] = sol
            rows = [list(r) for r in ic.logic_tiles[t]]
            for r, c, val in G.CLK_PAT:
                rows[r][c] = val
            for (lc, pin), (tr, src) in sol.items():
                for r, c in G.MUX_BITS[tr]:
                    rows[r][c] = "0"
            for (lc, pin), (tr, src) in sol.items():
                for r, c, val in G.TRACK_SRC[tr][src]:
                    rows[r][c] = val
                for r, c, val in G.LCIN[(lc, pin)][tr]:
                    rows[r][c] = val
            ic.logic_tiles[t] = ["".join(r) for r in rows]
    # input: pin 26 -> input buffer LC (spare LC in the input cell's tile)
    bx, by = cfg.tile(*cfg.in_cell)
    k, in_path = D.route_from_pin(ic, D.IN_LOC, (bx, by, cfg.buf_lc))
    # output: top-right cell's N-out LC -> pin 27
    ox, oy = cfg.tile(*cfg.out_cell)
    out_path = S.route_to_pin(ic, (ox, oy, cfg.lc["N"]), S.PIN_LOC[D.OUT_PIN])
    log(f"template {cfg.name()}: {len(routing)} tiles routed locally; input pin 26 -> LC{cfg.buf_lc}@({bx},{by}) "
        f"in_{k} via {len(in_path)} switches; output N-out LC{cfg.lc['N']}@({ox},{oy}) -> pin 27 via "
        f"{len(out_path)} switches")
    return {"ic": ic, "routing": routing, "in_k": k, "in_path": in_path, "out_path": out_path}


def apply_genome(tmpl, cfg, genome, clocked):
    """Copy of the template with all LUT/DFF bits written for this genome."""
    ic = copy.deepcopy(tmpl["ic"])
    cells = decode(genome, cfg)
    phys = {}
    for (u, v), c in cells.items():
        t = cfg.tile(u, v)
        faces = connected_faces(cfg, u, v)
        luts, dff = cell_luts(c, faces, cfg, clocked)
        rows = [list(r) for r in ic.logic_tiles[t]]
        for role, table in luts.items():
            lc = cfg.lc[role]
            for k in range(16):
                r, cc = G.lut_pos(lc, k)
                rows[r][cc] = "1" if (table >> k) & 1 else "0"
            r, cc = G.dff_pos(lc)
            rows[r][cc] = "1" if (role == "F" and dff) else "0"
            phys[(t[0], t[1], lc)] = {"lut": table, "dff": role == "F" and dff}
        if (u, v) == cfg.in_cell:
            lc = cfg.buf_lc
            table = sum(1 << kk for kk in range(16) if (kk >> tmpl["in_k"]) & 1)
            for kk in range(16):
                r, cc = G.lut_pos(lc, kk)
                rows[r][cc] = "1" if (table >> kk) & 1 else "0"
            phys[(t[0], t[1], lc)] = {"lut": table, "dff": False}
        ic.logic_tiles[t] = ["".join(r) for r in rows]
    return ic, phys


def write_bin(ic, path_noext):
    """asc + bin (template already carries the column-buffer bits)."""
    asc = path_noext + ".asc"
    ic.write_file(asc)
    lines = open(asc).read().splitlines()
    if len(lines) < 2 or lines[1] != ".comment":      # same layout as span_route.finish (size check S3/S4)
        open(asc, "w").write("\n".join([lines[0], ".comment"] + lines[1:]) + "\n")
    G.run(f"icepack {asc} {path_noext}.bin")
    return path_noext + ".bin"


# ------------------------------------------------------------------ reference model (cell level)
def simulate_cells(cfg, genome, tone, clocked, settle_iters=200):
    """Cycle model: tone[c] = input during clock cycle c. Combinational part settled by iteration;
    returns (trace of pin 27 per cycle, converged flag). Registers (F with reg=1) start at 0."""
    cells = decode(genome, cfg)
    regs = {p: 0 for p, c in cells.items() if c["reg"] and clocked}
    outs = {p: {d: 0 for d in DIRS} for p in cells}
    Fv = {p: 0 for p in cells}
    trace, conv = [], True
    for cyc in range(len(tone)):
        for it in range(settle_iters):
            changed = False
            for p, c in cells.items():
                faces = connected_faces(cfg, *p)
                a = {}
                for d in DIRS:
                    if d not in faces:
                        a[d] = cfg.edge_const
                    elif faces[d][0] == "input":
                        a[d] = tone[cyc]
                    else:
                        a[d] = outs[faces[d][1]][OPP[d]]
                f = regs[p] if p in regs else func_unit(c, a)
                o = {d: out_value(c, d, f, a, cfg.inv) for d in DIRS}
                if o != outs[p] or f != Fv[p]:
                    outs[p], Fv[p], changed = o, f, True
            if not changed:
                break
        else:
            conv = False
        trace.append(outs[cfg.out_cell]["N"])
        # clock edge: registers take their function value
        for p in regs:
            c = cells[p]
            faces = connected_faces(cfg, *p)
            a = {d: (cfg.edge_const if d not in faces else tone[cyc] if faces[d][0] == "input"
                     else outs[faces[d][1]][OPP[d]]) for d in DIRS}
            regs[p] = func_unit(c, a)
    return trace, conv


# ------------------------------------------------------------------ hand-made test genomes
def blank(cfg, fill_o=0):
    return {(u, v): {"x1": 0, "x2": 0, "x3": 0, "y2": 2, "y3": 2, "o": {d: fill_o for d in DIRS}, "reg": 0}
            for u in range(cfg.W) for v in range(cfg.H)}


def cells_to_genome(cfg, cells):
    g = []
    for v in range(cfg.H):
        for u in range(cfg.W):
            c = cells[(u, v)]
            g += encode_cell(c["x1"], c["x2"], c["x3"], c["y2"], c["y3"], c["o"], c["reg"])
    return g


def sel_for(Xd, from_d):
    return [d for d in DIRS if d != Xd].index(from_d) + 1


def wire_genome(cfg, invert_func=False, reg=False):
    """Input cell -> east along the top row -> top-right cell N-out.
    Input cell: F = N input (or NOT N, or registered); E-out = F. Cells to the east: E-out = W;
    top-right cell: N-out = W. Everything else F = 0, outputs = F."""
    cells = blank(cfg)
    iu, iv = cfg.in_cell
    c = cells[(iu, iv)]
    c.update({"x1": 0, "x2": 0, "x3": 0, "y2": 1 if invert_func else 0, "y3": 1 if invert_func else 0,
              "reg": int(reg)})
    c["o"]["E"] = 0
    for u in range(iu + 1, cfg.W):
        cells[(u, iv)]["o"]["E"] = sel_for("E", "W")
    cells[cfg.out_cell]["o"]["N"] = sel_for("N", "W")
    return cells_to_genome(cfg, cells)


def const_genome(cfg, value):
    """Output cell F = constant; its N-out = F (the output then reads value XOR INV)."""
    cells = blank(cfg)
    oc = cells[cfg.out_cell]
    oc["y2"] = oc["y3"] = 3 if value else 2
    oc["o"]["N"] = 0
    return cells_to_genome(cfg, cells)
