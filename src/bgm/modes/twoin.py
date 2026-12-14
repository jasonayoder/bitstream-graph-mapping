"""Mode ``twoin``: one 2-input LUT node per tile on a square N/E/S/W grid (journals 15, two-input nodes and the full
fabric, and 17, the digital task pilot).

Layout: logical column u -> physical x ``cols[u]``, row v -> y ``rows[v]``; one node per tile on LC ``node_lc``.
RAM-column crossings use fixed span paths (PathFinder) ending on reserved local tracks. Dead-end edges read
``edge_const``. The input pin (26) reaches an identity LUT on ``buf_lc`` in the input node's tile.

Genome per node (row-major over v then u):

- ``inputs="news"`` (9 bits): A (2 bits), B (2 bits), f (4 bits, output = f[a + 2b]), reg (1 bit);
  input codes 0..3 = N, S, E, W.
- ``inputs="news_own_zero"`` (11 bits): A (3 bits), B (3 bits), f, reg; codes ``input_codes`` (default
  N, S, E, W, own, 0, 0, 0) - the fabric contract's {N, E, S, W, own output, 0}.

Output: ``output="fixed"`` (``out_node``) or ``output="pin_gene"``: 8 extra genome bits, two 4-bit Gray-coded fields
(row value, column value; MSB first) mapped to floor(value * n / 16); a pin on the input node moves to the next node
in row-major order (the user's task suite, docs/references/user). Every reachable output node has a precomputed,
collateral-free route to pin 27.

``clamp_input``: the input node's output is the input bit (its genome is ignored) - the fabric contract."""

from __future__ import annotations

import copy
from collections import defaultdict

from bgm.chip.env import pin_locations
from bgm.chip.tables import dff_pos, lut_pos, tables
from bgm.chip.template import io_template
from bgm.modes.base import Mode, finish_template, register
from bgm.phenotype.model import Node, Phenotype
from bgm.route.nets import net_id
from bgm.route.pathfinder import apply_steps, pathfinder, row_graph
from bgm.route.pins import route_from_pin, route_to_pin

DV = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
DIRS = "NSEW"
BUF, INV = 0b1010, 0b0101
COLS = (1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24)
IN_PIN, OUT_PIN = "26", "27"


def gray_to_int(bits) -> int:
    """Decode a Gray-coded bit list (most significant bit first) to an integer. Why Gray code: neighbouring values
    differ in one bit, so a single mutation of the output-pin gene moves the output to a nearby node."""
    v = 0
    for b in bits:  # MSB first
        v = (v << 1) | ((v & 1) ^ b)
    return v


@register("twoin")
class TwoIn(Mode):
    """Mode ``twoin``: a grid of 2-input nodes, one per logic tile. Each node picks two inputs (from its N/S/E/W
    neighbours, or with ``inputs: news_own_zero`` also its own output or constant 0), applies any 2-input function
    (4-bit truth table) and optionally registers its output. The preset ``fabric8`` is the standard 8×8 grid
    (tiles x 17..10, y 30..23) with the input clamped at node (0, 0) and the output at (7, 7) or chosen by the pin
    gene. Genome layout in the module docstring."""

    TEMPLATE_VERSION = 1

    def __init__(
        self,
        cols=COLS,
        rows=None,
        node_lc: int = 0,
        buf_lc: int = 7,
        in_node=None,
        out_node=None,
        edge_const: int = 0,
        clamp_input: bool = False,
        no_input: bool = False,
        inputs: str = "news",
        input_codes=("N", "S", "E", "W", "own", "0", "0", "0"),
        output: str = "fixed",
        preset: str | None = None,
    ):
        """Set up the grid from the options (columns/rows of tiles, logic cells used, input and output node, edge
        constant, input set, output mode, or a ``preset``) and validate them."""
        if preset == "fabric8" or preset == "fabric":
            n = 8
            cols, rows = [17 - u for u in range(n)], [30 - v for v in range(n)]
            in_node, out_node, clamp_input = (0, 0), out_node or (n - 1, n - 1), True
        elif preset is not None:
            raise ValueError(f"unknown preset {preset!r}")
        self.no_input = bool(no_input)
        if self.no_input:  # input-free experiments (e.g. variance maximisation): no pin-26 route, nothing clamped
            clamp_input = False
        self.cols = tuple(cols)
        self.rows = tuple(rows) if rows is not None else tuple(range(1, 31))
        self.W, self.H = len(self.cols), len(self.rows)
        self.node_lc, self.buf_lc, self.edge_const = node_lc, buf_lc, edge_const
        top = self.H - 1  # defaults: full-fabric positions (x 15 / x 18, top row), else top-left / top-right
        self.in_node = tuple(in_node) if in_node is not None else ((self.cols.index(15) if 15 in self.cols else 0), top)
        self.out_node = (
            tuple(out_node) if out_node is not None else ((self.cols.index(18) if 18 in self.cols else self.W - 1), top)
        )
        self.clamp_input, self.inputs, self.output = clamp_input, inputs, output
        if inputs not in ("news", "news_own_zero") or output not in ("fixed", "pin_gene"):
            raise ValueError("inputs must be news|news_own_zero, output fixed|pin_gene")
        self.codes = tuple("NSEW") if inputs == "news" else tuple(input_codes)
        self.ibits = 2 if inputs == "news" else 3
        if len(self.codes) != 2**self.ibits or not set(self.codes) <= set("NSEW") | {"own", "0"}:
            raise ValueError("input_codes: 8 entries of N, S, E, W, own, 0 (news: N, S, E, W)")
        self.ibits = 2 if inputs == "news" else 3
        self.node_bits = 2 * self.ibits + 5  # two input choices + 4-bit truth table + register bit
        if buf_lc == node_lc:
            raise ValueError("buf_lc must differ from node_lc")
        self.input_face()  # validates the input node position

    # ---------------------------------------------------------------- geometry
    def options(self) -> dict:
        """The options that determine the template (the cache key)."""
        return {
            "cols": self.cols,
            "rows": self.rows,
            "node_lc": self.node_lc,
            "buf_lc": self.buf_lc,
            "in_node": self.in_node,
            "out_node": self.out_node if self.output == "fixed" else None,
            "edge_const": self.edge_const,
            "clamp_input": self.clamp_input,
            "no_input": self.no_input,
            "inputs": self.inputs,
            "codes": self.codes,
            "output": self.output,
        }

    @property
    def genome_length(self) -> int:
        """W × H nodes × bits per node (9 or 11), plus 8 bits with the output-pin gene."""
        return self.W * self.H * self.node_bits + (8 if self.output == "pin_gene" else 0)

    def tile(self, u, v):
        """The chip tile (x, y) of grid node (u, v)."""
        return (self.cols[u], self.rows[v])

    def input_face(self) -> str:
        """The side of the input node that faces off the grid (where pin 26's signal arrives); the input node must be
        on the edge."""
        u, v = self.in_node
        for d in DIRS:
            du, dv = DV[d]
            if not (0 <= u + du < self.W and 0 <= v + dv < self.H):
                return d
        raise ValueError("input node must be on the grid edge")

    def face_sources(self, u, v) -> dict:
        """dir -> ('node', (nu, nv)) | ('input', None) | None (dead end)."""
        out = {}
        for d, (du, dv) in DV.items():
            nu, nv = u + du, v + dv
            out[d] = ("node", (nu, nv)) if 0 <= nu < self.W and 0 <= nv < self.H else None
        if (u, v) == self.in_node and not self.no_input:
            out[self.input_face()] = ("input", None)
        return out

    def crossings(self):
        """Neighbour connections that jump over a RAM column (adjacent grid columns whose tiles are not adjacent):
        they need fixed long-wire paths in the template. Returns (source tile, destination tile, destination node,
        side)."""
        out = []
        for v in range(self.H):
            for u in range(self.W - 1):
                a, b = self.tile(u, v), self.tile(u + 1, v)
                if b[0] - a[0] > 1:
                    out.append((a, b, (u + 1, v), "W"))
                    out.append((b, a, (u, v), "E"))
        return out

    def pin_node(self, gene) -> tuple[int, int]:
        """The output node chosen by the 8-bit pin gene: two Gray-coded 4-bit fields (row, column) scaled to the
        grid; if that is the input node, the next node in row-major order."""
        r = gray_to_int(gene[:4]) * self.H // 16
        c = gray_to_int(gene[4:8]) * self.W // 16
        node = (c, r)
        if node == self.in_node:  # next node in row-major order (v outer, u inner)
            i = (r * self.W + c + 1) % (self.W * self.H)
            node = (i % self.W, i // self.W)
        return node

    def output_candidates(self) -> list:
        """Every node that can drive the output: the fixed output node, or all nodes reachable by some pin gene (each
        gets a precomputed route to pin 27)."""
        if self.output == "fixed":
            return [self.out_node]
        seen = []
        for g in range(256):
            n = self.pin_node([(g >> (7 - i)) & 1 for i in range(8)])
            if n not in seen:
                seen.append(n)
        return seen

    # ---------------------------------------------------------------- genome
    def safety_groups(self) -> list[list[int]]:
        """Per node: its two input choices together (the router picks tracks for the pair), each truth-table bit and
        the register alone; the 8-bit pin gene together (one precomputed route per value)."""
        groups, nb, ib = [], self.node_bits, self.ibits
        for n in range(self.W * self.H):
            s = n * nb
            groups.append(list(range(s, s + 2 * ib)))
            groups += [[s + 2 * ib + k] for k in range(5)]
        if self.output == "pin_gene":
            groups.append(list(range(self.W * self.H * nb, self.W * self.H * nb + 8)))
        return groups

    def decode_nodes(self, genome) -> tuple[dict, tuple[int, int]]:
        """Read the genome into per-node settings {A, B, f, reg} (input codes, truth table, register) and the output
        node; a clamped input node is overwritten with a buffer of the input."""
        if len(genome) != self.genome_length:
            raise ValueError(f"genome length {len(genome)} != {self.genome_length}")
        nodes, i, ib = {}, 0, self.ibits
        for v in range(self.H):
            for u in range(self.W):
                b = genome[i : i + self.node_bits]
                i += self.node_bits
                a = b[0] * 2 + b[1] if ib == 2 else b[0] * 4 + b[1] * 2 + b[2]
                bb = b[2] * 2 + b[3] if ib == 2 else b[3] * 4 + b[4] * 2 + b[5]
                fb = b[2 * ib : 2 * ib + 4]
                nodes[(u, v)] = {
                    "A": a,
                    "B": bb,
                    "f": fb[0] | fb[1] << 1 | fb[2] << 2 | fb[3] << 3,
                    "reg": b[2 * ib + 4],
                }
        if self.clamp_input:
            d = self.codes.index(self.input_face())
            nodes[self.in_node] = {"A": d, "B": d, "f": BUF, "reg": 0}
        out = self.pin_node(genome[i : i + 8]) if self.output == "pin_gene" else self.out_node
        return nodes, out

    def encode_nodes(self, nodes: dict, pin_gene=None) -> list[int]:
        """The inverse of ``decode_nodes``: per-node settings (and pin gene) back to a genome (used by reference
        circuits)."""
        g, ib = [], self.ibits
        for v in range(self.H):
            for u in range(self.W):
                n = nodes[(u, v)]
                g += [(n["A"] >> (ib - 1 - k)) & 1 for k in range(ib)]
                g += [(n["B"] >> (ib - 1 - k)) & 1 for k in range(ib)]
                g += [(n["f"] >> k) & 1 for k in range(4)] + [n["reg"]]
        if self.output == "pin_gene":
            g += list(pin_gene if pin_gene is not None else [0] * 8)
        return g

    def code(self, d: str) -> int:
        """The input code of a direction name (N, S, E, W, own, 0) in this mode's code table."""
        return self.codes.index(d)

    def _src(self, u, v, code, faces):
        """The phenotype source an input code means for node (u, v): a neighbour node, the node itself, the external
        input, or a constant (also for a neighbour off the grid edge)."""
        c = self.codes[code]
        if c == "0":
            return ("const", 0)
        if c == "own":
            return ("node", (u, v))
        s = faces[c]
        if s is None:
            return ("const", self.edge_const)
        if s[0] == "input":
            return ("input", "in")
        return ("node", s[1])

    def decode(self, genome, clocked: bool = True) -> Phenotype:
        """Genome → phenotype: one node per grid position with its two sources, truth table and register (registers
        only in clocked runs), output = the output node."""
        nodes, out = self.decode_nodes(genome)
        ph = {}
        for (u, v), n in nodes.items():
            faces = self.face_sources(u, v)
            ph[(u, v)] = Node(
                inputs=(self._src(u, v, n["A"], faces), self._src(u, v, n["B"], faces)),
                func=n["f"],
                reg=bool(n["reg"]) and clocked,
                tile=self.tile(u, v),
                lc=self.node_lc,
            )
        return Phenotype(ph, {"out": ("node", out)}, ("in",), {"mode": self.name})

    # ---------------------------------------------------------------- template
    def _route_crossings(self, ic, log):
        """Route all RAM-column crossings with PathFinder, row by row, each ending on a reserved local track of the
        destination tile; writes the switches into ``ic`` and returns {(node, side): track} and the switches used."""
        t, lc = tables(), self.node_lc
        reserved = {f"local_g{g}_{lc}" for g in range(4)}
        bylane = defaultdict(list)
        for src, dst, dnode, d in self.crossings():
            bylane[dst[1]].append((src, dst, dnode, d))
        fixed, switches = {}, []
        for y, items in sorted(bylane.items()):
            adj = row_graph(y, 1, 24)
            blocked = {net_id(dt[0], dt[1], tr) for (_, dt, _, _) in items for tr in reserved}
            blocked |= {net_id(dt[0], dt[1], f"local_g{g}_{self.buf_lc}") for (_, dt, _, _) in items for g in range(4)}
            sig = []
            for src, dst, _, _ in items:
                tg = [
                    net_id(dst[0], dst[1], f"local_g{g}_{i}")
                    for g in range(4)
                    for i in range(8)
                    if f"local_g{g}_{i}" not in reserved and i != self.buf_lc
                ]
                sig.append((net_id(src[0], src[1], f"lutff_{lc}/out"), tg))
            r = pathfinder(adj, sig, blocked)
            if r is None:
                raise RuntimeError(f"row {y}: crossing routing failed")
            for (_, dst, dnode, d), (_, steps) in zip(items, r):
                last = steps[-1]
                assert last[4].startswith("local_g") and (last[0], last[1]) == dst, last
                fixed[(dnode, d)] = last[4]
                switches += apply_steps(ic, steps)
        del t
        log(f"crossings: {len(fixed)} fixed span paths, {len(switches)} switches")
        return fixed, switches

    def _solve_pair(self, spec, a_dir, b_dir, avoid):
        """spec: dir -> ('local', sig) | ('fixed', track) | None. -> {dir: (pin, track, sig)} or None."""
        t, lc = tables(), self.node_lc
        need = [d for d in dict.fromkeys([a_dir, b_dir]) if d is not None and spec.get(d) is not None]
        best = None

        def bt(i, used_p, used_t, acc):
            """Backtracking over the needed signals: try each free pin and compatible free track; stops at the first
            complete solution."""
            nonlocal best
            if best is not None:
                return
            if i == len(need):
                best = dict(acc)
                return
            d = need[i]
            kind, val = spec[d]
            opts = t.sig_tracks.get(val, []) if kind == "local" else [val]
            for p in range(4):
                if p in used_p:
                    continue
                for tr in opts:
                    if tr not in t.lcin[(lc, p)] or tr in used_t or (kind == "local" and tr in avoid):
                        continue
                    acc[d] = (p, tr, val if kind == "local" else ("fixed", tr))
                    bt(i + 1, used_p | {p}, used_t | {tr}, acc)
                    del acc[d]

        bt(0, frozenset(), frozenset(), {})
        return best

    def build_template(self, log=print) -> dict:
        """Build the template: clock to every node tile, RAM-column crossings, the input route (pin 26 → the buffer
        cell of the input tile), the output route(s) to pin 27 (one per candidate with the pin gene), and for
        every node a wiring table for every (A, B) input choice. Finishes with the column-buffer repair and its
        invariance check."""
        t = tables()
        ic = io_template()
        for u in range(self.W):
            for v in range(self.H):
                x, y = self.tile(u, v)
                rows = [list(r) for r in ic.logic_tiles[(x, y)]]
                for r, c, val in t.clk_pat:
                    rows[r][c] = val
                ic.logic_tiles[(x, y)] = ["".join(r) for r in rows]
        fixed, switches = self._route_crossings(ic, log)
        pins = pin_locations()
        bx, by = self.tile(*self.in_node)
        if self.no_input:
            k, in_path = None, []
        else:
            k, in_path = route_from_pin(ic, pins[IN_PIN], (bx, by, self.buf_lc))
        out_routes = {}
        if self.output == "fixed":
            ox, oy = self.tile(*self.out_node)
            out_routes[self.out_node] = route_to_pin(ic, (ox, oy, self.node_lc), pins[OUT_PIN])
        io_tracks = defaultdict(set)
        for x, y, e in list(in_path) + [s for p in out_routes.values() for s in p]:
            for nm in (e[2], e[3]):
                if nm.startswith("local_g"):
                    io_tracks[(x, y)].add(nm)
        if self.output == "pin_gene":  # one route per candidate, each on its own copy (only one is applied)
            for node in self.output_candidates():
                trial = copy.deepcopy(ic)
                ox, oy = self.tile(*node)
                path = route_to_pin(trial, (ox, oy, self.node_lc), pins[OUT_PIN])
                for x, y, e in path:
                    if (x, y) in {self.tile(uu, vv) for uu in range(self.W) for vv in range(self.H)}:
                        for nm in (e[2], e[3]):
                            if nm.startswith("local_g"):
                                raise RuntimeError(f"output route of {node} uses a local track in a node tile")
                out_routes[node] = path
        combos = {}
        for u in range(self.W):
            for v in range(self.H):
                x, y = self.tile(u, v)
                spec = {}
                for d, s in self.face_sources(u, v).items():
                    if s is None:
                        spec[d] = None
                    elif s[0] == "input":
                        spec[d] = ("local", (0, 0, self.buf_lc))
                    elif ((u, v), d) in fixed:
                        spec[d] = ("fixed", fixed[((u, v), d)])
                    else:
                        nx, ny = self.tile(*s[1])
                        spec[d] = ("local", (nx - x, ny - y, self.node_lc))
                spec["own"] = ("local", (0, 0, self.node_lc))
                spec["0"] = None
                avoid = frozenset(io_tracks.get((x, y), ()))
                table = {}
                for A in range(8 if self.ibits == 3 else 4):
                    for B in range(8 if self.ibits == 3 else 4):
                        sol = self._solve_pair(spec, self.codes[A], self.codes[B], avoid)
                        if sol is None:
                            raise RuntimeError(f"node {(u, v)} combo {(A, B)} unroutable")
                        table[(A, B)] = sol
                combos[(u, v)] = table
        tmpl = {
            "ic": ic,
            "fixed": fixed,
            "switches": switches,
            "combos": combos,
            "in_k": k,
            "in_path": in_path,
            "out_routes": out_routes,
            "io_tracks": {tt: sorted(v) for tt, v in io_tracks.items()},
        }
        finish_template(self, tmpl, log)
        log(
            f"template twoin {self.W}x{self.H}: {len(combos)} nodes routable; input -> LC{self.buf_lc}@({bx},{by}) "
            f"in_{k}; {len(out_routes)} output route(s); column buffers repaired, colbuf invariance OK"
        )
        return tmpl

    # ---------------------------------------------------------------- compile
    def compile(self, template: dict, genome, clocked: bool = True):
        """Genome → configuration + netlist: for every node, clear its input multiplexers, wire the chosen (A, B)
        from the template's table, write the truth table expanded to the LUT's 4 pins, and the flip-flop bit; set
        the input buffer; apply the chosen output route."""
        from bgm.chip.env import set_pattern, tile_dict

        t, lc = tables(), self.node_lc
        ic = copy.deepcopy(template["ic"])
        nodes, out = self.decode_nodes(genome)
        netlist = {}
        pins_loc = pin_locations()
        for (u, v), n in nodes.items():
            tl = self.tile(u, v)
            rows = [list(r) for r in ic.logic_tiles[tl]]
            sol = template["combos"][(u, v)][(n["A"], n["B"])]
            for k in range(4):
                for r, c in t.mux_bits[f"lutff_{lc}/in_{k}"]:
                    rows[r][c] = "0"
            keep = set(template["io_tracks"].get(tl, ()))
            for g in range(4):
                if f"local_g{g}_{lc}" in keep:
                    continue
                for r, c in t.mux_bits[f"local_g{g}_{lc}"]:
                    rows[r][c] = "0"
            pin_of, drivers = {}, {}
            faces = self.face_sources(u, v)
            for d, (p, tr, sig) in sol.items():
                if not (isinstance(sig, tuple) and sig and sig[0] == "fixed"):
                    for r, c, val in t.track_src[tr][sig]:
                        rows[r][c] = val
                for r, c, val in t.lcin[(lc, p)][tr]:
                    rows[r][c] = val
                pin_of[d] = p
                if d == "own":
                    drivers[p] = (tl[0], tl[1], lc)
                elif faces[d][0] == "input":
                    drivers[p] = (tl[0], tl[1], self.buf_lc)
                else:
                    nx, ny = self.tile(*faces[d][1])
                    drivers[p] = (nx, ny, lc)
            ca, cb = self.codes[n["A"]], self.codes[n["B"]]

            def val(d, k, faces=faces, pin_of=pin_of):
                """The value LUT input pattern ``k`` gives input ``d``: a constant for 0 or an off-grid side, else
                the bit of the LUT pin that input was wired to."""
                if d == "0" or (d in faces and faces[d] is None):
                    return 0 if d == "0" else self.edge_const
                return (k >> pin_of[d]) & 1

            # The node's 2-input function becomes a 4-input LUT table: for each of the 16 LUT input patterns, look
            # up the node's inputs A and B on the pins they were wired to.
            table = 0
            for k in range(16):
                a, b = val(ca, k), val(cb, k)
                if (n["f"] >> (a + 2 * b)) & 1:
                    table |= 1 << k
            for k in range(16):
                r, c = lut_pos(lc, k)
                rows[r][c] = "1" if (table >> k) & 1 else "0"
            r, c = dff_pos(lc)
            dff = bool(n["reg"]) and clocked
            rows[r][c] = "1" if dff else "0"
            netlist[(tl[0], tl[1], lc)] = {"lut": table, "dff": dff, "pins": drivers}
            if (u, v) == self.in_node and not self.no_input:
                bl, kin = self.buf_lc, template["in_k"]
                tb = sum(1 << kk for kk in range(16) if (kk >> kin) & 1)
                for kk in range(16):
                    r, c = lut_pos(bl, kk)
                    rows[r][c] = "1" if (tb >> kk) & 1 else "0"
                netlist[(tl[0], tl[1], bl)] = {"lut": tb, "dff": False, "pins": {kin: f"io:{pins_loc[IN_PIN]}"}}
            ic.logic_tiles[tl] = ["".join(r) for r in rows]
        if self.output == "pin_gene":
            for x, y, e in template["out_routes"][out]:
                d = tile_dict(ic, x, y)
                d[(x, y)] = set_pattern(d[(x, y)], e[0])
        ox, oy = self.tile(*out)
        netlist["_outputs"] = {f"io:{pins_loc[OUT_PIN]}": (ox, oy, lc)}
        return ic, netlist

    # ---------------------------------------------------------------- reference genomes
    def path_genome(self, path, regs=(), pin_gene=None) -> list[int]:
        """Nodes on ``path`` (from a neighbour of the input / the input node to the output) buffer the previous node
        (A = B = that face); nodes at path indices in ``regs`` are registered; all others are constant 0."""
        zero = self.code("0") if "0" in self.codes else 0
        nodes = {(u, v): {"A": zero, "B": zero, "f": 0, "reg": 0} for u in range(self.W) for v in range(self.H)}
        inv = {vv: k for k, vv in DV.items()}
        for i, p in enumerate(path):
            if i == 0:
                face = self.input_face() if p == self.in_node and not self.clamp_input else None
            else:
                prev = path[i - 1]
                face = inv[(prev[0] - p[0], prev[1] - p[1])]
            if face is None:
                continue
            nodes[p] = {"A": self.code(face), "B": self.code(face), "f": BUF, "reg": int(i in regs)}
        return self.encode_nodes(nodes, pin_gene)

    def constant_genome(self, value: int) -> list[int]:
        """A genome whose every node outputs the constant ``value`` (a control circuit)."""
        nodes = {
            (u, v): {"A": 0, "B": 0, "f": 0b1111 if value else 0, "reg": 0}
            for u in range(self.W)
            for v in range(self.H)
        }
        return self.encode_nodes(nodes)
