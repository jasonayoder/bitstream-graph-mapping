"""Mode ``thompson``: Thompson-style cells (XC6200 cell restricted to nearest neighbours); design in journals 13 (grid
modes) and 14 (first evolution in Thompson mode).

One cell per logic tile in a W x H block at (x0, y0); 5 LCs per cell (roles F, N, S, E, W): the function unit F and
four output multiplexers. Input pin 26 -> buffer LC ``buf_lc`` in the input cell's tile -> its N face; output = the
output cell's N-out LC -> pin 27. Dead-end faces read ``edge_const``. Routing is fixed in the template; a genome only
changes LUT/DFF bits.

Genome per cell (19 bits, raster v then u): x1, x2, x3 (2 bits each: source of the function-unit inputs, N, S, E, W
arriving signal); y2, y3 (2 bits: 0 = X, 1 = NOT X, 2 = 0, 3 = 1); F = Y2 if X1 else Y3; oN, oS, oE, oW (2 bits: 0 =
F, 1..3 = the arriving signal of the other faces in N, S, E, W order); reg (F registered, clocked runs only). Outputs
are ``selection XOR inv`` (Thompson: the output multiplexer connects "via an inversion").

Phenotype: per cell the nodes ("F", u, v) (3 inputs) and ("N" | "S" | "E" | "W", u, v) (1 input: a buffer or an
inverter of the selected signal), in that order per cell (the legacy cell-level sweep order)."""

from __future__ import annotations

import copy

from bgm.chip.env import pin_locations
from bgm.chip.tables import dff_pos, lut_pos, tables
from bgm.chip.template import io_template
from bgm.modes.base import Mode, finish_template, register
from bgm.phenotype.model import Node, Phenotype
from bgm.route.pins import route_from_pin, route_to_pin

DIRS = "NSEW"
DV = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
PIN = {"N": 0, "S": 1, "E": 2, "W": 3}
BITS_PER_CELL = 19
IN_PIN, OUT_PIN = "26", "27"


def func_unit(c, a) -> int:
    """The function unit F of one cell for the arriving signals ``a`` (side → bit): X1 selects between Y2 (from X2)
    and Y3 (from X3), each of which is X, NOT X, 0 or 1 — the XC6200-style multiplexer cell of Thompson's
    experiment."""
    srcs = [a[DIRS[c["x1"]]], a[DIRS[c["x2"]]], a[DIRS[c["x3"]]]]

    def y(code, xv):
        """One Y input: the selected signal ``xv``, its inverse, or a constant, by its 2-bit code."""
        return (xv, 1 - xv, 0, 1)[code]

    return y(c["y2"], srcs[1]) if srcs[0] else y(c["y3"], srcs[2])


def others(d) -> list[str]:
    """The three sides other than ``d``, in N, S, E, W order (an output multiplexer chooses among them)."""
    return [x for x in DIRS if x != d]


@register("thompson")
class Thompson(Mode):
    """Mode ``thompson``: a W × H block of Thompson-style cells, one per logic tile, each using five logic cells (the
    function unit F and four output multiplexers N, S, E, W). Routing is fixed in the template; a genome only
    changes LUT and flip-flop bits. Genome layout in the module docstring."""

    TEMPLATE_VERSION = 1

    def __init__(self, W=10, H=10, x0=9, y0=21, roles=(0, 1, 2, 3, 4), buf_lc=6, in_u=6, inv=True, edge_const=0):
        """Block size and origin tile, the logic cells used for the roles F, N, S, E, W, the input buffer cell, the
        column of the input cell (top row), whether outputs are inverted, the edge constant."""
        self.W, self.H, self.x0, self.y0 = W, H, x0, y0
        self.roles = tuple(roles)
        self.lc = dict(zip("FNSEW", self.roles))
        self.buf_lc, self.inv, self.edge_const = buf_lc, int(inv), edge_const
        self.in_cell, self.out_cell = (in_u, H - 1), (W - 1, H - 1)
        if buf_lc in self.roles or len(set(self.roles)) != 5:
            raise ValueError("roles: 5 distinct LCs, buf_lc not among them")
        if not 0 <= in_u < W:
            raise ValueError("in_u outside the grid")

    def options(self) -> dict:
        """The options that determine the template (the cache key)."""
        return {
            "W": self.W,
            "H": self.H,
            "x0": self.x0,
            "y0": self.y0,
            "roles": self.roles,
            "buf_lc": self.buf_lc,
            "in_u": self.in_cell[0],
            "inv": self.inv,
            "edge_const": self.edge_const,
        }

    @property
    def genome_length(self) -> int:
        """Cells × 19 bits."""
        return self.W * self.H * BITS_PER_CELL

    def tile(self, u, v):
        """The chip tile (x, y) of cell (u, v)."""
        return (self.x0 + u, self.y0 + v)

    def faces(self, u, v) -> dict:
        """For cell (u, v): side → the neighbouring cell or the external input (the input cell's north side);
        off-grid sides are missing."""
        out = {}
        for d, (du, dv) in DV.items():
            nu, nv = u + du, v + dv
            if 0 <= nu < self.W and 0 <= nv < self.H:
                out[d] = ("cell", (nu, nv))
        if (u, v) == self.in_cell:
            out["N"] = ("input", None)
        return out

    # ---------------------------------------------------------------- genome
    def decode_cells(self, genome) -> dict:
        """Read the genome into per-cell settings (x1, x2, x3, y2, y3, the four output selections, register)."""
        if len(genome) != self.genome_length:
            raise ValueError(f"genome length {len(genome)} != {self.genome_length}")
        cells, i = {}, 0
        for v in range(self.H):
            for u in range(self.W):
                b = genome[i : i + BITS_PER_CELL]
                i += BITS_PER_CELL

                def f2(j, b=b):
                    """The 2-bit field starting at bit ``j`` of this cell's genome bits."""
                    return b[j] * 2 + b[j + 1]

                cells[(u, v)] = {
                    "x1": f2(0),
                    "x2": f2(2),
                    "x3": f2(4),
                    "y2": f2(6),
                    "y3": f2(8),
                    "o": {d: f2(10 + 2 * k) for k, d in enumerate(DIRS)},
                    "reg": b[18],
                }
        return cells

    def safety_groups(self) -> list[list[int]]:
        """Per cell: the function unit's 10 bits together (x1, x2, x3 choose its inputs and y2, y3 its function; all
        five shape one truth table), each output selector's 2 bits together, the register alone. Routing is fixed in
        the template."""
        groups = []
        for c in range(self.W * self.H):
            s = c * BITS_PER_CELL
            groups.append(list(range(s, s + 10)))
            groups += [[s + 10 + 2 * k, s + 11 + 2 * k] for k in range(4)]
            groups.append([s + 18])
        return groups

    @staticmethod
    def encode_cell(x1=0, x2=0, x3=0, y2=2, y3=2, o=None, reg=0) -> list[int]:
        """One cell's settings as its 19 genome bits (defaults: everything constant 0)."""
        o = o or {d: 0 for d in DIRS}
        bits = []
        for val in (x1, x2, x3, y2, y3, o["N"], o["S"], o["E"], o["W"]):
            bits += [val >> 1 & 1, val & 1]
        return bits + [reg]

    def encode_cells(self, cells) -> list[int]:
        """All cells' settings as a genome (used by reference circuits)."""
        g = []
        for v in range(self.H):
            for u in range(self.W):
                c = cells[(u, v)]
                g += self.encode_cell(c["x1"], c["x2"], c["x3"], c["y2"], c["y3"], c["o"], c["reg"])
        return g

    def _arriving(self, u, v):
        """dir -> phenotype source of the arriving signal."""
        f = self.faces(u, v)
        out = {}
        for d in DIRS:
            if d not in f:
                out[d] = ("const", self.edge_const)
            elif f[d][0] == "input":
                out[d] = ("input", "in")
            else:
                nu, nv = f[d][1]
                out[d] = ("node", (OPP[d], nu, nv))
        return out

    def decode(self, genome, clocked: bool = True) -> Phenotype:
        """Genome → phenotype: per cell the function-unit node F (three inputs, its truth table from y2/y3, optional
        register) and four 1-input output nodes (buffer or inverter of F or of another arriving signal)."""
        cells = self.decode_cells(genome)
        nodes = {}
        for (u, v), c in cells.items():
            arr = self._arriving(u, v)
            ins = (arr[DIRS[c["x1"]]], arr[DIRS[c["x2"]]], arr[DIRS[c["x3"]]])
            table = 0
            for k in range(8):  # input j of F = x_{j+1}
                x1, x2, x3 = k & 1, (k >> 1) & 1, (k >> 2) & 1
                val = (x2, 1 - x2, 0, 1)[c["y2"]] if x1 else (x3, 1 - x3, 0, 1)[c["y3"]]
                table |= val << k
            x, yy = self.tile(u, v)
            nodes[("F", u, v)] = Node(ins, table, reg=bool(c["reg"]) and clocked, tile=(x, yy), lc=self.lc["F"])
            for d in DIRS:
                sel = c["o"][d]
                src = ("node", ("F", u, v)) if sel == 0 else arr[others(d)[sel - 1]]
                nodes[(d, u, v)] = Node((src,), 0b01 if self.inv else 0b10, tile=(x, yy), lc=self.lc[d])
        return Phenotype(nodes, {"out": ("node", ("N", *self.out_cell))}, ("in",), {"mode": self.name})

    # ---------------------------------------------------------------- template
    def tile_requirements(self, u, v):
        """The local wiring one cell needs: F reads every arriving side, each output multiplexer reads F and the
        other arriving sides (pins fixed per side)."""
        L, f = self.lc, self.faces(u, v)
        x, y = self.tile(u, v)

        def src_of(d):
            """Where the signal arriving on side ``d`` comes from: the input buffer, or the facing output multiplexer
            of the neighbouring cell."""
            kind, nb = f[d]
            if kind == "input":
                return (0, 0, self.buf_lc)
            nx, ny = self.tile(*nb)
            return (nx - x, ny - y, L[OPP[d]])

        reqs = [(L["F"], PIN[d], src_of(d)) for d in f]
        for Xd in DIRS:
            reqs.append((L[Xd], PIN[Xd], (0, 0, L["F"])))
            reqs += [(L[Xd], PIN[d], src_of(d)) for d in f if d != Xd]
        return reqs

    @staticmethod
    def solve_tracks(reqs):
        """Legacy thompson.solve_tracks: {(lc, pin): (track, src)} or None."""
        t = tables()
        order = sorted(reqs, key=lambda r: len([tr for tr in t.sig_tracks[r[2]] if tr in t.lcin[(r[0], r[1])]]))
        used, out = {}, {}

        def bt(i):
            """Backtracking step: give requirement ``i`` a compatible local track (shared only by the same signal),
            then try the rest."""
            if i == len(order):
                return True
            lc, pin, src = order[i]
            for tr in t.sig_tracks[src]:
                if tr not in t.lcin[(lc, pin)] or (tr in used and used[tr] != src):
                    continue
                new = tr not in used
                used[tr] = src
                out[(lc, pin)] = (tr, src)
                if bt(i + 1):
                    return True
                if new:
                    del used[tr]
            return False

        return dict(out) if bt(0) else None

    def build_template(self, log=print) -> dict:
        """Build the template: for every cell, solve and write its fixed local wiring and the clock; route pin 26 to
        the input buffer and the output cell's N multiplexer to pin 27; repair the column buffers and check their
        invariance."""
        t = tables()
        ic = io_template()
        routing = {}
        for u in range(self.W):
            for v in range(self.H):
                tl = self.tile(u, v)
                sol = self.solve_tracks(self.tile_requirements(u, v))
                if sol is None:
                    raise RuntimeError(f"tile {tl}: local routing failed (try other roles)")
                routing[tl] = sol
                rows = [list(r) for r in ic.logic_tiles[tl]]
                for r, c, val in t.clk_pat:
                    rows[r][c] = val
                for (_lc, _pin), (tr, _src) in sol.items():
                    for r, c in t.mux_bits[tr]:
                        rows[r][c] = "0"
                for (lc, pin), (tr, src) in sol.items():
                    for r, c, val in t.track_src[tr][src]:
                        rows[r][c] = val
                    for r, c, val in t.lcin[(lc, pin)][tr]:
                        rows[r][c] = val
                ic.logic_tiles[tl] = ["".join(r) for r in rows]
        pins = pin_locations()
        bx, by = self.tile(*self.in_cell)
        k, in_path = route_from_pin(ic, pins[IN_PIN], (bx, by, self.buf_lc))
        ox, oy = self.tile(*self.out_cell)
        out_path = route_to_pin(ic, (ox, oy, self.lc["N"]), pins[OUT_PIN])
        tmpl = {"ic": ic, "routing": routing, "in_k": k, "in_path": in_path, "out_path": out_path}
        finish_template(self, tmpl, log)
        log(
            f"template thompson {self.W}x{self.H} at ({self.x0},{self.y0}): input LC{self.buf_lc}@({bx},{by}) in_{k}; "
            f"output N-out LC{self.lc['N']}@({ox},{oy}) -> pin 27; colbuf invariance OK"
        )
        return tmpl

    # ---------------------------------------------------------------- compile
    def cell_luts(self, c, faces, clocked):
        """The five 16-entry LUT tables of one cell (F and the four output multiplexers, inversion included) for the
        pins the template wired, plus F's register flag."""
        ec = self.edge_const

        def arriving(k):
            """The arriving side values for LUT input pattern ``k`` (the edge constant for off-grid sides)."""
            return {d: ((k >> PIN[d]) & 1) if d in faces else ec for d in DIRS}

        luts = {"F": sum(1 << k for k in range(16) if func_unit(c, arriving(k)))}
        for Xd in DIRS:
            tt = 0
            for k in range(16):
                a = arriving(k)
                fval = (k >> PIN[Xd]) & 1
                sel = c["o"][Xd]
                val = fval if sel == 0 else a[others(Xd)[sel - 1]]
                if val ^ self.inv:
                    tt |= 1 << k
            luts[Xd] = tt
        return luts, bool(c["reg"]) and clocked

    def compile(self, template: dict, genome, clocked: bool = True):
        """Genome → configuration + netlist: write each cell's five LUT tables and F's flip-flop bit (wiring is
        already in the template), set the input buffer, record what drives every pin for the read-back check."""
        ic = copy.deepcopy(template["ic"])
        cells = self.decode_cells(genome)
        pins_loc = pin_locations()
        netlist = {}
        for (u, v), c in cells.items():
            tl = self.tile(u, v)
            f = self.faces(u, v)
            luts, dff = self.cell_luts(c, f, clocked)
            rows = [list(r) for r in ic.logic_tiles[tl]]

            def drv(d, tl=tl, f=f):
                """The logic cell that drives side ``d`` of this cell (recorded in the netlist)."""
                kind, nb = f[d]
                if kind == "input":
                    return (tl[0], tl[1], self.buf_lc)
                nx, ny = self.tile(*nb)
                return (nx, ny, self.lc[OPP[d]])

            for role, table in luts.items():
                lc = self.lc[role]
                for k in range(16):
                    r, cc = lut_pos(lc, k)
                    rows[r][cc] = "1" if (table >> k) & 1 else "0"
                r, cc = dff_pos(lc)
                rows[r][cc] = "1" if (role == "F" and dff) else "0"
                if role == "F":
                    pins = {PIN[d]: drv(d) for d in f}
                else:
                    pins = {PIN[role]: (tl[0], tl[1], self.lc["F"])}
                    pins.update({PIN[d]: drv(d) for d in f if d != role})
                netlist[(tl[0], tl[1], lc)] = {"lut": table, "dff": role == "F" and dff, "pins": pins}
            if (u, v) == self.in_cell:
                lc, kin = self.buf_lc, template["in_k"]
                table = sum(1 << kk for kk in range(16) if (kk >> kin) & 1)
                for kk in range(16):
                    r, cc = lut_pos(lc, kk)
                    rows[r][cc] = "1" if (table >> kk) & 1 else "0"
                netlist[(tl[0], tl[1], lc)] = {"lut": table, "dff": False, "pins": {kin: f"io:{pins_loc[IN_PIN]}"}}
            ic.logic_tiles[tl] = ["".join(r) for r in rows]
        ox, oy = self.tile(*self.out_cell)
        netlist["_outputs"] = {f"io:{pins_loc[OUT_PIN]}": (ox, oy, self.lc["N"])}
        return ic, netlist

    # ---------------------------------------------------------------- reference genomes
    def blank(self, fill_o=0):
        """Settings for every cell with F = 0 and all output multiplexers set to ``fill_o`` (a starting point for
        reference circuits)."""
        return {
            (u, v): {"x1": 0, "x2": 0, "x3": 0, "y2": 2, "y3": 2, "o": {d: fill_o for d in DIRS}, "reg": 0}
            for u in range(self.W)
            for v in range(self.H)
        }

    def wire_genome(self, invert_func=False, reg=False) -> list[int]:
        """Input cell -> east along the top row -> output cell's N-out (legacy thompson.wire_genome)."""
        cells = self.blank()
        iu, iv = self.in_cell
        c = cells[(iu, iv)]
        c.update({"y2": 1 if invert_func else 0, "y3": 1 if invert_func else 0, "reg": int(reg)})
        c["o"]["E"] = 0
        for u in range(iu + 1, self.W):
            cells[(u, iv)]["o"]["E"] = others("E").index("W") + 1
        cells[self.out_cell]["o"]["N"] = others("N").index("W") + 1
        return self.encode_cells(cells)

    def constant_genome(self, value: int) -> list[int]:
        """Output cell F = value, N-out = F (the pin reads value XOR inv)."""
        cells = self.blank()
        oc = cells[self.out_cell]
        oc["y2"] = oc["y3"] = 3 if value else 2
        return self.encode_cells(cells)
