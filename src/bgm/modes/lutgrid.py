"""LUT-grid modes on one logic island (journal 13, grid modes): ``onein`` (1 input chosen per node), ``zigzag`` (4
inputs, period-3 zigzag rows, 100 % density) and ``alt4`` (4 inputs, LC alternating with the column parity, 50 %).

Layout (dead-end edges reading ``edge_const``; torus/RAM-column crossings for these modes: later):

- ``onein``: square grid, node (u, v) at tile (x0 + u, y0 + v), LC ``layer``.
- ``zigzag``: rows horizontal (E = rgt, W = lft); the N step cycles top / tnl / tnr with v mod 3, i.e. node (u, v)
  at tile (x0 + u + s(v), y0 + v) with s = [0, 0, -1] (rows of type 2 shifted left by one), LC ``layer``.
- ``alt4``: square grid, node (u, v) at LC ``layer`` + ((x0 + u) mod 2) (``layer`` even).

Genome per node, row-major (v outer, u inner):

- 4-input modes (17 bits): f (16 bits, output = f[N | E << 1 | S << 2 | W << 3]), reg.
- ``onein`` (5 bits, ``inputs="news"``; 6 bits with ``"news_own_zero"``): direction (2 | 3 bits), f (2 bits: output
  for input 0, for input 1), reg.

I/O as in ``twoin``: pin 26 -> identity LUT on ``buf_lc`` in the input node's tile, read on its dead-end face (or the
input node is clamped to the input: ``clamp_input``); output fixed (``out_node``) or the 8-bit Gray pin gene."""

from __future__ import annotations

import copy

from bgm.chip.env import pin_locations, set_pattern, tile_dict
from bgm.chip.tables import dff_pos, lut_pos, tables
from bgm.chip.template import io_template
from bgm.modes.base import Mode, finish_template, register
from bgm.modes.twoin import gray_to_int
from bgm.phenotype.model import Node, Phenotype
from bgm.route.local import solve
from bgm.route.pins import route_from_pin, route_to_pin

DV = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}
ORDER = "NESW"  # logical input order of 4-input nodes
IN_PIN, OUT_PIN = "26", "27"
ZZ_SHIFT = (0, 0, -1)


class _LutGrid(Mode):
    """Common implementation of the LUT-grid modes ``onein``, ``zigzag`` and ``alt4`` (one logic island, one node per
    grid position; the subclass sets ``kind``). 4-input nodes read all four neighbours through wiring fixed in the
    template; ``onein`` nodes choose one input per genome."""

    TEMPLATE_VERSION = 1
    kind = "?"

    def __init__(
        self,
        W=8,
        H=8,
        x0=10,
        y0=23,
        layer=0,
        buf_lc=7,
        in_node=(0, 0),
        out_node=None,
        edge_const=0,
        clamp_input=True,
        inputs="news",
        output="fixed",
        input_codes=("N", "S", "E", "W", "own", "0", "0", "0"),
    ):
        """Set up the grid from the options (size, origin tile, logic-cell layer, input buffer cell, input and output
        node, edge constant, input set, output mode) and check that it fits inside one logic island."""
        self.W, self.H, self.x0, self.y0, self.layer, self.buf_lc = W, H, x0, y0, layer, buf_lc
        self.in_node = tuple(in_node)
        self.out_node = tuple(out_node) if out_node is not None else (W - 1, H - 1)
        self.edge_const, self.clamp_input, self.inputs, self.output = edge_const, clamp_input, inputs, output
        if output not in ("fixed", "pin_gene") or inputs not in ("news", "news_own_zero"):
            raise ValueError("output fixed|pin_gene; inputs news|news_own_zero")
        if self.kind != "onein" and inputs != "news":
            raise ValueError("4-input modes read N, E, S, W (inputs=news)")
        self.codes = tuple("NSEW") if inputs == "news" else tuple(input_codes)
        self.ibits = 2 if inputs == "news" else 3
        if len(self.codes) != 2**self.ibits:
            raise ValueError("input_codes: 8 entries")
        lcs = {self.lc_of(u, v) for u in range(W) for v in range(H)}
        if buf_lc in lcs:
            raise ValueError(f"buf_lc {buf_lc} collides with node LCs {sorted(lcs)}")
        tiles = {self.tile(u, v) for u in range(W) for v in range(H)}
        xs = {t[0] for t in tiles}
        if not (xs <= set(range(1, 6)) or xs <= set(range(7, 19)) or xs <= set(range(20, 25))) or not all(
            1 <= t[1] <= 30 for t in tiles
        ):
            raise ValueError(f"{self.kind}: the grid must lie inside one logic island (x 1-5, 7-18 or 20-24, y 1-30)")
        self.input_face()

    # ---------------------------------------------------------------- geometry
    def tile(self, u, v):
        """The chip tile (x, y) of grid node (u, v); ``zigzag`` shifts every third row one tile left."""
        if self.kind == "zigzag":
            return (self.x0 + u + ZZ_SHIFT[v % 3], self.y0 + v)
        return (self.x0 + u, self.y0 + v)

    def lc_of(self, u, v):
        """The logic cell used by node (u, v): ``layer``, or for ``alt4`` alternating between ``layer`` and ``layer``
        + 1 with the column parity."""
        return self.layer + (self.tile(u, v)[0] % 2 if self.kind == "alt4" else 0)

    def options(self) -> dict:
        """The options that determine the template (the cache key)."""
        return {
            "W": self.W,
            "H": self.H,
            "x0": self.x0,
            "y0": self.y0,
            "layer": self.layer,
            "buf_lc": self.buf_lc,
            "in_node": self.in_node,
            "out_node": self.out_node if self.output == "fixed" else None,
            "edge_const": self.edge_const,
            "clamp_input": self.clamp_input,
            "codes": self.codes,
            "output": self.output,
        }

    def input_face(self) -> str:
        """The side of the input node that faces off the grid (where pin 26's signal arrives); the input node must be
        on the edge."""
        u, v = self.in_node
        for d, (du, dv) in DV.items():
            if not (0 <= u + du < self.W and 0 <= v + dv < self.H):
                return d
        raise ValueError("input node must be on the grid edge")

    def face_sources(self, u, v) -> dict:
        """For node (u, v): side → the neighbour node, the external input (input node's outer side), or None (off the
        grid edge)."""
        out = {}
        for d, (du, dv) in DV.items():
            nu, nv = u + du, v + dv
            out[d] = ("node", (nu, nv)) if 0 <= nu < self.W and 0 <= nv < self.H else None
        if (u, v) == self.in_node:
            out[self.input_face()] = ("input", None)
        return out

    def pin_node(self, gene):
        """The output node chosen by the 8-bit Gray-coded pin gene (as in ``twoin``)."""
        r = gray_to_int(gene[:4]) * self.H // 16
        c = gray_to_int(gene[4:8]) * self.W // 16
        node = (c, r)
        if node == self.in_node:
            i = (r * self.W + c + 1) % (self.W * self.H)
            node = (i % self.W, i // self.W)
        return node

    def output_candidates(self):
        """Every node that can drive the output (the fixed output node, or all nodes some pin gene selects)."""
        if self.output == "fixed":
            return [self.out_node]
        seen = []
        for g in range(256):
            n = self.pin_node([(g >> (7 - i)) & 1 for i in range(8)])
            if n not in seen:
                seen.append(n)
        return seen

    @property
    def node_bits(self):
        """Genome bits per node: 17 for 4-input nodes (16-bit truth table + register), 5-6 for ``onein`` (input
        choice, 2-bit function, register)."""
        return self.ibits + 3 if self.kind == "onein" else 17

    @property
    def genome_length(self) -> int:
        """Nodes × bits per node, plus 8 bits with the output-pin gene."""
        return self.W * self.H * self.node_bits + (8 if self.output == "pin_gene" else 0)

    # ---------------------------------------------------------------- genome
    def safety_groups(self) -> list[list[int]]:
        """Per node: onein — its input choice together, its 2-bit function together, the register alone; 4-input
        nodes (wiring fixed) — each truth-table bit and the register alone. The pin gene together."""
        groups, nb, ib = [], self.node_bits, self.ibits
        for n in range(self.W * self.H):
            s = n * nb
            if self.kind == "onein":
                groups += [list(range(s, s + ib)), [s + ib, s + ib + 1], [s + ib + 2]]
            else:
                groups += [[s + k] for k in range(17)]
        if self.output == "pin_gene":
            groups.append(list(range(self.W * self.H * nb, self.W * self.H * nb + 8)))
        return groups

    def decode_nodes(self, genome):
        """Read the genome into per-node settings and the output node; a clamped input node is overwritten with a
        buffer of the input."""
        if len(genome) != self.genome_length:
            raise ValueError(f"genome length {len(genome)} != {self.genome_length}")
        nodes, i, nb = {}, 0, self.node_bits
        for v in range(self.H):
            for u in range(self.W):
                b = genome[i : i + nb]
                i += nb
                if self.kind == "onein":
                    d = 0
                    for k in range(self.ibits):
                        d = d * 2 + b[k]
                    f = b[self.ibits] | b[self.ibits + 1] << 1
                    nodes[(u, v)] = {"d": d, "f": f, "reg": b[self.ibits + 2]}
                else:
                    nodes[(u, v)] = {"f": sum(b[k] << k for k in range(16)), "reg": b[16]}
        if self.clamp_input:
            face = self.input_face()
            if self.kind == "onein":
                nodes[self.in_node] = {"d": self.codes.index(face), "f": 0b10, "reg": 0}
            else:
                j = ORDER.index(face)
                nodes[self.in_node] = {"f": sum(1 << k for k in range(16) if (k >> j) & 1), "reg": 0}
        out = self.pin_node(genome[i : i + 8]) if self.output == "pin_gene" else self.out_node
        return nodes, out

    def encode_nodes(self, nodes, pin_gene=None):
        """The inverse of ``decode_nodes`` (used by reference circuits)."""
        g = []
        for v in range(self.H):
            for u in range(self.W):
                n = nodes[(u, v)]
                if self.kind == "onein":
                    g += [(n["d"] >> (self.ibits - 1 - k)) & 1 for k in range(self.ibits)]
                    g += [n["f"] & 1, (n["f"] >> 1) & 1, n["reg"]]
                else:
                    g += [(n["f"] >> k) & 1 for k in range(16)] + [n["reg"]]
        if self.output == "pin_gene":
            g += list(pin_gene if pin_gene is not None else [0] * 8)
        return g

    def _src(self, u, v, d, faces):
        """The phenotype source a side name means for node (u, v): neighbour, own output, external input or constant."""
        if d == "0":
            return ("const", 0)
        if d == "own":
            return ("node", (u, v))
        s = faces[d]
        if s is None:
            return ("const", self.edge_const)
        return ("input", "in") if s[0] == "input" else ("node", s[1])

    def decode(self, genome, clocked: bool = True) -> Phenotype:
        """Genome → phenotype: ``onein`` nodes have one input, 4-input nodes read N, E, S, W in that order."""
        nodes, out = self.decode_nodes(genome)
        ph = {}
        for (u, v), n in nodes.items():
            faces = self.face_sources(u, v)
            if self.kind == "onein":
                ins = (self._src(u, v, self.codes[n["d"]], faces),)
            else:
                ins = tuple(self._src(u, v, d, faces) for d in ORDER)
            ph[(u, v)] = Node(ins, n["f"], reg=bool(n["reg"]) and clocked, tile=self.tile(u, v), lc=self.lc_of(u, v))
        return Phenotype(ph, {"out": ("node", out)}, ("in",), {"mode": self.name})

    # ---------------------------------------------------------------- template
    def _spec(self, u, v):
        """For node (u, v): which signal each side (and own/0) means for local routing, as (dx, dy, logic cell)
        relative to the node's tile."""
        x, y = self.tile(u, v)
        spec = {}
        for d, s in self.face_sources(u, v).items():
            if s is None:
                spec[d] = None
            elif s[0] == "input":
                spec[d] = (0, 0, self.buf_lc)
            else:
                nx, ny = self.tile(*s[1])
                spec[d] = (nx - x, ny - y, self.lc_of(*s[1]))
        spec["own"] = (0, 0, self.lc_of(u, v))
        spec["0"] = None
        return spec

    def build_template(self, log=print) -> dict:
        """Build the template: clock to every node tile, the input and output routes, and the local wiring — fixed
        for all four sides at once for 4-input nodes, one table per input choice for ``onein``. Finishes with the
        column-buffer repair and its invariance check."""
        t = tables()
        ic = io_template()
        for u in range(self.W):
            for v in range(self.H):
                tl = self.tile(u, v)
                rows = [list(r) for r in ic.logic_tiles[tl]]
                for r, c, val in t.clk_pat:
                    rows[r][c] = val
                ic.logic_tiles[tl] = ["".join(r) for r in rows]
        pins = pin_locations()
        bx, by = self.tile(*self.in_node)
        k, in_path = route_from_pin(ic, pins[IN_PIN], (bx, by, self.buf_lc))
        out_routes = {}
        if self.output == "fixed":
            ox, oy = self.tile(*self.out_node)
            out_routes[self.out_node] = route_to_pin(ic, (ox, oy, self.lc_of(*self.out_node)), pins[OUT_PIN])
        avoid: dict = {}
        for x, y, e in list(in_path) + [s for p in out_routes.values() for s in p]:
            for nm in (e[2], e[3]):
                if nm.startswith("local_g"):
                    avoid.setdefault((x, y), set()).add(nm)
        node_tiles = {self.tile(u, v) for u in range(self.W) for v in range(self.H)}
        if self.output == "pin_gene":
            for node in self.output_candidates():
                trial = copy.deepcopy(ic)
                ox, oy = self.tile(*node)
                path = route_to_pin(trial, (ox, oy, self.lc_of(*node)), pins[OUT_PIN])
                if any((x, y) in node_tiles and nm.startswith("local_g") for x, y, e in path for nm in (e[2], e[3])):
                    raise RuntimeError(f"output route of {node} uses a local track in a node tile")
                out_routes[node] = path
        # local routing. 4-input: all faces of all nodes of a tile at once (static). onein: per direction code.
        by_tile: dict = {}
        for u in range(self.W):
            for v in range(self.H):
                by_tile.setdefault(self.tile(u, v), []).append((u, v))
        tables_ = {}
        for tl, nodes in by_tile.items():
            av = frozenset(avoid.get(tl, ()))
            if self.kind == "onein":
                for u, v in nodes:
                    spec, lc = self._spec(u, v), self.lc_of(u, v)
                    for code, d in enumerate(self.codes):
                        if spec.get(d) is None:
                            tables_[((u, v), code)] = {}
                            continue
                        sol = solve([(lc, range(4), spec[d])], avoid=av)
                        if sol is None:
                            raise RuntimeError(f"node {(u, v)} direction {d} unroutable")
                        tables_[((u, v), code)] = sol
            else:
                reqs, owner = [], []
                for u, v in nodes:
                    spec, lc = self._spec(u, v), self.lc_of(u, v)
                    for d in ORDER:
                        if spec[d] is not None:
                            reqs.append((lc, range(4), spec[d]))
                            owner.append(((u, v), d))
                sol = solve(reqs, avoid=av)
                if sol is None:
                    raise RuntimeError(f"tile {tl}: 4-input local routing failed")
                rows = [list(r) for r in ic.logic_tiles[tl]]
                for (lc, p), (tr, src) in sol.items():
                    for r, c, val in t.track_src[tr][src]:
                        rows[r][c] = val
                    for r, c, val in t.lcin[(lc, p)][tr]:
                        rows[r][c] = val
                ic.logic_tiles[tl] = ["".join(r) for r in rows]
                for u, v in nodes:
                    lc = self.lc_of(u, v)
                    spec = self._spec(u, v)
                    pin_of = {}
                    for (lc2, p), (_tr, src) in sol.items():
                        if lc2 != lc:
                            continue
                        for d in ORDER:
                            if spec[d] == src and d not in pin_of:
                                pin_of[d] = p
                                break
                    tables_[(u, v)] = pin_of
        tmpl = {
            "ic": ic,
            "tables": tables_,
            "in_k": k,
            "in_path": in_path,
            "out_routes": out_routes,
            "avoid": {tt: sorted(s) for tt, s in avoid.items()},
        }
        finish_template(self, tmpl, log)
        log(
            f"template {self.kind} {self.W}x{self.H} at ({self.x0},{self.y0}) layer {self.layer}: input LC{self.buf_lc}"
            f"@({bx},{by}) in_{k}; {len(out_routes)} output route(s); colbuf invariance OK"
        )
        return tmpl

    # ---------------------------------------------------------------- compile
    def compile(self, template: dict, genome, clocked: bool = True):
        """Genome → configuration + netlist: per node, set the wiring (``onein``: the chosen input's), expand the
        node function to the 4-input LUT table over the pins actually wired, set the flip-flop bit; set the input
        buffer; apply the chosen output route."""
        t = tables()
        ic = copy.deepcopy(template["ic"])
        nodes, out = self.decode_nodes(genome)
        pins_loc = pin_locations()
        netlist = {}
        for (u, v), n in nodes.items():
            tl, lc = self.tile(u, v), self.lc_of(u, v)
            faces = self.face_sources(u, v)
            rows = [list(r) for r in ic.logic_tiles[tl]]

            def drv(d, tl=tl, faces=faces, u=u, v=v, lc=lc):
                """The logic cell that drives side ``d`` of this node (recorded in the netlist for the read-back
                check)."""
                if d == "own":
                    return (tl[0], tl[1], lc)
                s = faces[d]
                if s[0] == "input":
                    return (tl[0], tl[1], self.buf_lc)
                nx, ny = self.tile(*s[1])
                return (nx, ny, self.lc_of(*s[1]))

            if self.kind == "onein":
                keep = set(template["avoid"].get(tl, ()))
                for k in range(4):
                    for r, c in t.mux_bits[f"lutff_{lc}/in_{k}"]:
                        rows[r][c] = "0"
                for g in range(4):
                    if f"local_g{g}_{lc}" not in keep:
                        for r, c in t.mux_bits[f"local_g{g}_{lc}"]:
                            rows[r][c] = "0"
                d = self.codes[n["d"]]
                sol = template["tables"][((u, v), n["d"])]
                pins, pin = {}, None
                for (_lc, p), (tr, src) in sol.items():
                    for r, c, val in t.track_src[tr][src]:
                        rows[r][c] = val
                    for r, c, val in t.lcin[(lc, p)][tr]:
                        rows[r][c] = val
                    pin, pins[p] = p, drv(d)
                const = 0 if d == "0" else self.edge_const
                table = 0
                for k in range(16):
                    x = (k >> pin) & 1 if pin is not None else const
                    table |= ((n["f"] >> x) & 1) << k
            else:
                pin_of = template["tables"][(u, v)]
                pins = {p: drv(d) for d, p in pin_of.items()}
                table = 0
                for k in range(16):
                    idx = 0
                    for j, d in enumerate(ORDER):
                        x = (k >> pin_of[d]) & 1 if d in pin_of else self.edge_const
                        idx |= x << j
                    table |= ((n["f"] >> idx) & 1) << k
            for k in range(16):
                r, c = lut_pos(lc, k)
                rows[r][c] = "1" if (table >> k) & 1 else "0"
            r, c = dff_pos(lc)
            dff = bool(n["reg"]) and clocked
            rows[r][c] = "1" if dff else "0"
            netlist[(tl[0], tl[1], lc)] = {"lut": table, "dff": dff, "pins": pins}
            if (u, v) == self.in_node:
                bl, kin = self.buf_lc, template["in_k"]
                tb = sum(1 << kk for kk in range(16) if (kk >> kin) & 1)
                for kk in range(16):
                    r, c = lut_pos(bl, kk)
                    rows[r][c] = "1" if (tb >> kk) & 1 else "0"
                netlist[(tl[0], tl[1], bl)] = {"lut": tb, "dff": False, "pins": {kin: f"io:{pins_loc[IN_PIN]}"}}
            ic.logic_tiles[tl] = ["".join(r) for r in rows]
        if self.output == "pin_gene":
            for x, y, e in template["out_routes"][out]:
                dd = tile_dict(ic, x, y)
                dd[(x, y)] = set_pattern(dd[(x, y)], e[0])
        ox, oy = self.tile(*out)
        netlist["_outputs"] = {f"io:{pins_loc[OUT_PIN]}": (ox, oy, self.lc_of(*out))}
        return ic, netlist

    # ---------------------------------------------------------------- reference genomes
    def path_genome(self, path, regs=(), pin_gene=None):
        """Nodes on ``path`` copy the previous node; nodes at indices in ``regs`` registered; others constant 0."""
        inv = {vv: k for k, vv in DV.items()}
        if self.kind == "onein":
            zero = self.codes.index("0") if "0" in self.codes else 0
            nodes = {(u, v): {"d": zero, "f": 0, "reg": 0} for u in range(self.W) for v in range(self.H)}
        else:
            nodes = {(u, v): {"f": 0, "reg": 0} for u in range(self.W) for v in range(self.H)}
        for i, p in enumerate(path):
            if i == 0:
                continue
            prev = path[i - 1]
            face = inv[(prev[0] - p[0], prev[1] - p[1])]
            if self.kind == "onein":
                nodes[p] = {"d": self.codes.index(face), "f": 0b10, "reg": int(i in regs)}
            else:
                j = ORDER.index(face)
                nodes[p] = {"f": sum(1 << k for k in range(16) if (k >> j) & 1), "reg": int(i in regs)}
        return self.encode_nodes(nodes, pin_gene)

    def constant_genome(self, value: int):
        """A genome whose every node outputs the constant ``value`` (a control circuit)."""
        if self.kind == "onein":
            nodes = {
                (u, v): {"d": 0, "f": 0b11 if value else 0, "reg": 0} for u in range(self.W) for v in range(self.H)
            }
        else:
            nodes = {(u, v): {"f": 0xFFFF if value else 0, "reg": 0} for u in range(self.W) for v in range(self.H)}
        return self.encode_nodes(nodes)


@register("onein")
class OneIn(_LutGrid):
    """Mode ``onein``: each node chooses ONE input (a neighbour, or own/0) and a 1-input function (buffer, inverter,
    constant 0 or 1)."""

    kind = "onein"


@register("zigzag")
class Zigzag(_LutGrid):
    """Mode ``zigzag``: 4-input nodes whose rows are offset in a period-3 zigzag, so the grid uses every tile (100 %
    density)."""

    kind = "zigzag"

    def __init__(self, W=8, H=8, x0=11, y0=23, **kw):
        """Default grid: 8×8 starting at tile (11, 23)."""
        super().__init__(W=W, H=H, x0=x0, y0=y0, **kw)


@register("alt4")
class Alt4(_LutGrid):
    """Mode ``alt4``: 4-input nodes on every other logic cell, alternating with the column parity (50 % density)."""

    kind = "alt4"

    def __init__(self, W=8, H=8, x0=10, y0=23, layer=0, buf_lc=7, **kw):
        """Default grid: 8×8 starting at tile (10, 23); ``layer`` must be even (cell pairs 0/1, 2/3, ...)."""
        if layer % 2:
            raise ValueError("alt4: layer must be even (pairs 0/1, 2/3, 4/5, 6/7)")
        super().__init__(W=W, H=H, x0=x0, y0=y0, layer=layer, buf_lc=buf_lc, **kw)
