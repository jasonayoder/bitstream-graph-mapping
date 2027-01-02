#!/usr/bin/env python3
"""XOR time-delay networks with a block-RAM capture shell: the second generation of the reservoir design
(WORKLOG item 27, ``RESERVOIR_NOTES.md``).

    .venv312/bin/python pulse_decay/design5.py n1 > build/pulse_decay/n1.v          # normally called by build.py

Why a second design (``design4.py`` stays as the record of the first night): (1) some builds of ``design4`` returned
corrupted captures — its capture memory was one shift register of up to 3,840 flip-flops with a chip-wide enable,
and some placements broke it; here the samples go into block RAM, written with a plain address counter. (2) the
benchmarks need more than isolated nodes: here a variant is a **network** — any node may read the delayed output of
any node — with one or more **input channels**, longer input sequences and more captured signals.

- **Node** i: one lookup table, ``x_i = clear ? 0 : XOR of its sources``; a source is an input channel or the output
  of some node (itself included) after a **delay line**. At most three sources (the table's fourth input is
  ``clear``). A node with the input and two lines from itself is the reservoir of Haynes et al. 2015.
- **Delay line**: ``n`` delay elements, each two lookup tables in consecutive logic cells — a pair of inverters, or,
  for ``nbuf`` of them spread evenly, a pair of buffers (the fading knob: buffers keep the difference between rising
  and falling edges, which erodes pulses).
- **Placement**: nodes and lines are packed one after another down the logic columns (``COLUMNS``, rows
  ``ROWS``), every lookup table at a fixed logic cell: a node's table and then its delay lines, or — variants with
  ``"lines_first"`` — the lines and then the table, which keeps every hop of a chain between neighbouring cells; a
  node with ``"newcol"`` starts at the top of the next column.
- **Matched links** (``"matched": f`` in a variant's description; WORKLOG item 33): a link of a random Boolean
  network stands for a delay of one or two input bits. The fixed line of 7 or 15 cells takes that long only if its
  source node is a close neighbour: it leaves out the wire from the source to the line, which can cross the whole
  chip. So almost every link of the networks searched until 2027-01-01 is several nanoseconds too long, and the
  signals fall further behind the input with every node they pass. In a matched network the number of cells of every
  line is chosen so that its expected time, that wire included, comes closest to one or two bits (``hop_ns``).
  ``f`` = 1 uses the delays measured on board C; another ``f`` is for a chip on which everything takes ``f`` times
  as long. Every node has its own block of 32 logic cells — its table in the middle, one line from below, one from
  above — so changing one link moves nothing else. The description of the network itself does not change: its links
  still say 3 or 7 elements for one or two bits.
- **Shell (the chip's 48 MHz oscillator)**: command frame = start bit, ``clear``, ``go``, ``read``, and — only if
  ``go`` — the input sequence, ``L`` steps of ``B`` bits (channel 0 first). ``go`` plays one step per 48 MHz cycle
  into the input channels, then zeros, and writes ``S`` samples of all captured signals into block RAM (the nodes'
  outputs and ``taps`` points spread along every delay line, inversions undone). ``read`` puts them on pin 27, one
  bit per stream cycle, sample by sample (``frames5.py``). Input step i is on a node's sample i + 2.

**Two clock buffers on one oscillator.** The registers that drive the network (``clear``, the input) are clocked
through a second global buffer. Why: nextpnr has no way to mark a path as untimed; with one clock it took the path
register → unclocked network → capture register for a 48 MHz path that fails hopelessly, stopped optimising the
shell's real paths, and some builds then failed on the chip (lost input bits, corrupted captures — found on
2026-12-31). Paths between two clocks are not timed, so now the report shows the shell alone, and the build fails if
the shell does not meet 48 MHz.

As in ``design4``: pin 35 only clocks one toggling register (so it stays a pure clock input for the pin check), the
oscillator is taken through ordinary routing and an in-fabric global buffer, and the design drives only pin 27."""

from __future__ import annotations

import json
import os
import sys

from design import lut
from design4 import kinds

COLUMNS = (1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24)
ROWS = range(3, 29)
FUNCTIONS = {"and": 0b1000, "a&~b": 0b0010, "a": 0b1010, "~a&b": 0b0100, "b": 0b1100, "xor": 0b0110, "or": 0b1110}
# the two-input functions that give 0 for (0, 0): with them the all-zero state stays a fixed point

# Matched links (module docstring, "Matched links"): times in nanoseconds
BIT_NS = 1000 / 48  # one input bit = one period of the 48 MHz clock
TABLE_NS, SHORT_NS, LONG = 1.111, 1.550, 1.03  # measured on board C: a lookup table; the wire between two neighbouring
# cells of a line; the chip's delay of a longer wire relative to what the place-and-route tool states
NODE_CELL, BLOCK_ROWS, BLOCKS = 15, 4, len(ROWS) // 4  # a matched node's block of logic cells: the cell of the node's
# table, the block's height in tiles (of eight cells), blocks per column


def haynes(n1: int, n2: int, b1: int = 0, b2: int = 0, i: int = 0, ch: int = 0) -> dict:
    """Node ``i`` as a Haynes reservoir: the input and its own output after two delay lines."""
    return {"in": ch, "links": [(i, n1, b1), (i, n2, b2)]}


def random_net(seed: int, n: int = 12, n_in: int = 4, p_back: float = 0.25, lo: int = 2, hi: int = 14) -> list:
    """A random XOR network of ``n`` nodes (the same for the same ``seed``). The first ``n_in`` nodes read the input
    and one other node; every other node reads two or three nodes. A source is an EARLIER node (the signal flows
    forward) except with probability ``p_back``, when it is any node, itself included (a feedback loop). Delays:
    ``lo`` … ``hi`` delay elements, drawn at random; half of each line's elements are buffer pairs (the fading that
    made single nodes follow their input, experiments 6–9). Measured on board C: a lookup table of a delay line
    takes about 2.6 ns, so 4 elements are one input bit (20.8 ns)."""
    import random

    rnd, nodes = random.Random(f"net {seed}"), []
    for i in range(n):
        k = 1 if i < n_in else rnd.choice((2, 3))
        srcs = []
        for _ in range(k):
            back = rnd.random() < p_back or i == 0
            src = rnd.randrange(n) if back else rnd.randrange(i)
            el = rnd.randint(lo, hi)
            srcs.append((src, el, el // 2))
        nodes.append({"in": 0 if i < n_in else None, "links": srcs})
    return nodes


def layered_net(seed: int, n_xor: int = 10, n_second: int = 2, memory_bits: int = 10) -> list:
    """A structured network (the same for the same ``seed``), built on what the random networks showed — an XOR node
    scrambles what a linear readout could recall, and feedback without strong fading is chaotic:
    node 0 passes the input on; node 1 is node 0 after a plain delay line of ``memory_bits`` input bits with a
    captured point per bit (the linear memory); ``n_xor`` nodes each XOR two or three copies of node 0 delayed by
    1 … 6 bits, give or take an element (feed-forward: cannot be chaotic); ``n_second`` nodes XOR two of those; the
    last node is a damped feedback node as in experiments 6–9 (24 and 25 elements, half buffer pairs). Lines without
    feedback are inverter pairs only (nothing to damp). One input bit = 4 delay elements."""
    import random

    rnd = random.Random(f"layers {seed}")
    nodes = [{"in": 0, "links": []}, {"in": None, "links": [(0, 4 * memory_bits, 0, memory_bits)]}]
    for _ in range(n_xor):
        bits = rnd.sample(range(1, 7), rnd.choice((2, 3)))
        nodes.append({"in": None, "links": [(0, max(1, 4 * b + rnd.choice((-1, 0, 0, 1))), 0, 0) for b in bits]})
    first = range(2, 2 + n_xor)
    for _ in range(n_second):
        a, b = rnd.sample(first, 2)
        nodes.append({"in": None, "links": [(a, rnd.randint(2, 6), 0, 0), (b, rnd.randint(2, 6), 0, 0)]})
    i = len(nodes)
    nodes.append({"in": 0, "links": [(i, 24, 12, 3), (i, 25, 12, 3)]})
    return nodes


def systematic_net(span: int = 5, memory_bits: int = 10) -> list:
    """A network that wires up every parity of two and of three input bits within ``span`` + 1 consecutive bits, up
    to a shift in time (the readout looks at several samples, which supplies the shift): node 0 passes the input on;
    node 1 is the delay-line memory; one node per gap g = 1 … span XORs the input 1 and 1 + g bits back; one node
    per pair a < b XORs the input 1, 1 + a and 1 + b bits back; two second-layer nodes make the parity of four and
    of five consecutive bits out of those; the last node is the damped feedback node. One bit = 4 delay elements."""
    el = lambda bits: 4 * bits  # noqa: E731
    nodes = [{"in": 0, "links": []}, {"in": None, "links": [(0, el(memory_bits), 0, memory_bits)]}]
    for g in range(1, span + 1):
        nodes.append({"in": None, "links": [(0, el(1), 0, 0), (0, el(1 + g), 0, 0)]})
    pair01 = 2  # the node of gap 1: bits 1 and 2 back
    triples = {}
    for a in range(1, span + 1):
        for b in range(a + 1, span + 1):
            triples[(a, b)] = len(nodes)
            nodes.append({"in": None, "links": [(0, el(1), 0, 0), (0, el(1 + a), 0, 0), (0, el(1 + b), 0, 0)]})
    # parity of four consecutive bits = (bits 1, 2) xor (the same two bits later);
    # of five = (bits 1, 2, 3) xor (bits 1, 2 three bits later)
    nodes.append({"in": None, "links": [(pair01, 1, 0, 0), (pair01, 1 + el(2), 0, 0)]})
    nodes.append({"in": None, "links": [(triples[(1, 2)], 1, 0, 0), (pair01, 1 + el(3), 0, 0)]})
    i = len(nodes)
    nodes.append({"in": 0, "links": [(i, 24, 12, 3), (i, 25, 12, 3)]})
    return nodes


def aligned_net(span: int = 5, memory_bits: int = 10) -> list:
    """``systematic_net`` with the delays aligned. Why: there every XOR node had its own delay lines, and where a
    line ran on into the next logic column (or its end lay far from the node) the copies arrived a fraction of a bit
    apart — half of those nodes did not compute the parity they were wired for. Here ONE chain carries the input:
    node 0 passes it on, node k is node k − 1 one bit later (three inverter pairs and a buffer; with the node's own
    table eight lookup tables = one bit on this chip, measured), and every XOR node reads chain nodes by direct
    wires: gaps 1 … ``span`` (pairs), all pairs a < b (triples), parity of four and of five consecutive bits (a
    second layer), and the damped feedback node."""
    nodes = [{"in": 0, "links": []}] + [{"in": None, "links": [(k - 1, 3, 0, 0, 1)]} for k in range(1, memory_bits + 1)]
    wire = lambda src: (src, 0, 0, 0, 0)  # noqa: E731
    pair = {}
    for g in range(1, span + 1):
        pair[g] = len(nodes)
        nodes.append({"in": None, "links": [wire(1), wire(1 + g)]})
    triple = {}
    for a in range(1, span + 1):
        for b in range(a + 1, span + 1):
            triple[(a, b)] = len(nodes)
            nodes.append({"in": None, "links": [wire(1), wire(1 + a), wire(1 + b)]})
    nodes.append({"in": None, "links": [wire(pair[1]), wire(3), wire(4)]})  # bits 1, 2, 3, 4 back
    nodes.append({"in": None, "links": [wire(triple[(1, 2)]), wire(4), wire(5)]})  # bits 1 … 5 back
    i = len(nodes)
    nodes.append({"in": 0, "links": [(i, 24, 12, 3), (i, 25, 12, 3)]})
    return nodes


def boolean_net(seed: int, n: int = 24, n_in: int = 4, functions=tuple(FUNCTIONS), two_bit: float = 0.3,
                channels: int = 1) -> list:  # fmt: skip
    """A random Boolean network in unclocked logic (the same for the same ``seed``): every node computes a random
    two-input function (from ``functions``) of two random nodes, each arriving one input bit later (three inverter
    pairs, a buffer and the node's own table = 8 lookup tables) or, with probability ``two_bit``, two bits later;
    the first ``n_in`` nodes XOR the input onto their function (with several input ``channels``, node i takes
    channel i modulo the number of channels). Why: XOR passes every change on (maximal
    sensitivity: the random XOR networks were chaotic); AND and OR lose changes, and random Boolean networks with
    two inputs per node sit near the border between order and chaos (cf. Snyder, Goudarzi and Teuscher 2012, 2013,
    cited by Haynes et al.). Nothing re-times the signals: they stay aligned to the input only as far as the delays
    are exact."""
    import random

    rnd, nodes = random.Random(f"boolean {seed}"), []
    for i in range(n):
        lks = [(rnd.randrange(n), 7 if rnd.random() < two_bit else 3, 0, 0, 1) for _ in range(2)]
        nodes.append({"in": i % channels if i < n_in else None, "links": lks, "fn": rnd.choice(functions)})
    return nodes


def equaliser_net(bits: int = 4, memory: int = 8, depth: int = 6, columns: bool = False) -> list:
    """A network for an input of ``bits`` bits per step (one channel each), e.g. a quantised signal sample: per
    channel an aligned chain of ``memory`` bits (as in ``aligned_net``); and at each of the positions 1 … ``depth``
    of the chains, XOR nodes over every subset of two or more channels (direct wires). Why: the parities of the
    subsets of a sample's bits are a complete basis for the functions of that sample, so a linear readout of this
    network can apply ANY function to each of the last ``depth`` samples and add the results — the structure that
    undoes a channel made of a linear filter followed by a distortion (WORKLOG item 27, channel equalisation)."""
    import itertools

    wire = lambda src: (src, 0, 0, 0, 0)  # noqa: E731
    chain = lambda ch, k: ch * (memory + 1) + k  # noqa: E731  (node index of channel ch, k bits back)
    nodes = []
    for ch in range(bits):
        nodes.append({"in": ch, "links": [], "newcol": columns})  # ``columns``: every chain in its own column
        nodes += [{"in": None, "links": [(chain(ch, k - 1), 3, 0, 0, 1)]} for k in range(1, memory + 1)]
    for k in range(1, depth + 1):
        made = {}
        for size in range(2, bits + 1):
            for sub in itertools.combinations(range(bits), size):
                if size <= 3:
                    lks = [wire(chain(ch, k)) for ch in sub]
                else:  # more than three inputs: a smaller subset's node plus the remaining channels
                    lks = [wire(made[sub[: size - 2]])] + [wire(chain(ch, k)) for ch in sub[size - 2 :]]
                made[sub] = len(nodes)
                nodes.append({"in": None, "links": lks, "newcol": columns and k == 1 and not made})
    return nodes


# name -> nodes [{"in": input channel or None, "links": [link, …]}] (``link()`` explains a link), samples S, input
# bits per step B, input steps L, captured points per delay line unless the link says otherwise
VARIANTS = {
    "n0": {"nodes": [haynes(5, 3, 1, 0)], "S": 20, "B": 1, "L": 12, "taps": 2},  # small, for the simulation
    # the first night's best pair (design4's y12) on the new shell
    "n1": {"nodes": [haynes(17, 18, 9, 9, 0), haynes(48, 49, 24, 24, 1)], "S": 80, "B": 1, "L": 64, "taps": 6},
    # random networks of 12 nodes (three different ones), mostly feed-forward, and one with more feedback
    "n2": {"nodes": random_net(2), "S": 80, "B": 1, "L": 64, "taps": 1},
    "n3": {"nodes": random_net(3), "S": 80, "B": 1, "L": 64, "taps": 1},
    "n4": {"nodes": random_net(4), "S": 80, "B": 1, "L": 64, "taps": 1},
    "n5": {"nodes": random_net(5, p_back=0.6), "S": 80, "B": 1, "L": 64, "taps": 1},
    # structured networks: delay-line memory + feed-forward XOR nodes + one damped feedback node (two random draws)
    "n6": {"nodes": layered_net(6), "S": 80, "B": 1, "L": 64, "taps": 1},
    "n7": {"nodes": layered_net(7), "S": 80, "B": 1, "L": 64, "taps": 1},
    "n8": {"nodes": systematic_net(), "S": 80, "B": 1, "L": 64, "taps": 0},  # every parity of 2 and 3 bits in 6
    "n9": {"nodes": aligned_net(), "S": 80, "B": 1, "L": 64, "taps": 0},  # the same with one shared, aligned chain
    # random Boolean networks of 24 nodes with bit-aligned delays: mixed functions (three draws), XOR only, no XOR
    "b1": {"nodes": boolean_net(1), "S": 80, "B": 1, "L": 64, "taps": 0},
    "b2": {"nodes": boolean_net(2), "S": 80, "B": 1, "L": 64, "taps": 0},
    "b3": {"nodes": boolean_net(3), "S": 80, "B": 1, "L": 64, "taps": 0},
    "b4": {"nodes": boolean_net(1, functions=("xor",)), "S": 80, "B": 1, "L": 64, "taps": 0},
    "b5": {"nodes": boolean_net(1, functions=("and", "or", "a&~b", "~a&b")), "S": 80, "B": 1, "L": 64, "taps": 0},
}


VARIANTS["q1"] = {"nodes": equaliser_net(), "S": 68, "B": 4, "L": 64, "taps": 0}  # channel equalisation, 4-bit samples
# the same with every chain in its own column and its hops between neighbouring cells (q1's chains ran late)
VARIANTS["q2"] = {"nodes": equaliser_net(columns=True), "S": 68, "B": 4, "L": 64, "taps": 0, "lines_first": True}

# a scan of random Boolean networks (experiment 17): sixteen draws, eight with all seven functions ("s<seed>a") and
# eight without XOR and without the two copy functions ("s<seed>b")
for _seed in range(10, 18):
    VARIANTS[f"s{_seed}a"] = {"nodes": boolean_net(_seed), "S": 80, "B": 1, "L": 64, "taps": 0}
    VARIANTS[f"s{_seed}b"] = {"nodes": boolean_net(_seed, functions=("and", "or", "a&~b", "~a&b")), "S": 80, "B": 1,
                              "L": 64, "taps": 0}  # fmt: skip


# further variants from a file (the search over wirings, ``evolve_res.py``): {name: {"nodes": …, "S": …, …}}
if os.environ.get("PULSE_VARIANTS"):
    with open(os.environ["PULSE_VARIANTS"]) as _f:
        VARIANTS.update(json.load(_f))


def spec(variant: str) -> dict:
    """The variant's parameters."""
    return VARIANTS[variant]


class Sites:
    """Hands out logic cells in packing order: down each column, eight per tile; ``new_column`` skips to the top of
    the next column (so that a chain does not run across a column boundary, which costs a fraction of a bit)."""

    def __init__(self):
        """Start at the top of the first column."""
        self.col, self.k = 0, 0

    def new_column(self):
        """Continue at the top of the next column (unless already at a column's top)."""
        if self.k:
            self.col, self.k = self.col + 1, 0

    def next(self) -> str:
        """The next free logic cell."""
        if self.k == len(ROWS) * 8:
            self.col, self.k = self.col + 1, 0
        site = f"X{COLUMNS[self.col]}/Y{ROWS[self.k // 8]}/lc{self.k % 8}"
        self.k += 1
        return site


def link(lk: tuple) -> tuple:
    """A link in full: (source node, delay elements, buffer pairs, captured points or None, extra buffer cells).
    Zero elements and zero extra cells = a direct wire from the source's output."""
    src, n, nbuf, *rest = lk
    return src, n, nbuf, (rest[0] if rest else None), (rest[1] if len(rest) > 1 else 0)


def line_kinds(lk: tuple) -> list[str]:
    """Per lookup table of a link's delay line: "i" inverter or "b" buffer (pairs, then the extra buffers)."""
    _, n, nbuf, _, extra = link(lk)
    return [k for k in kinds(n, nbuf) for _ in (0, 1)] + ["b"] * extra


def node_table(node: dict) -> int:
    """The node's 16-entry truth table (inputs: its sources in order, padded with 0, then clear; clear = 1 → 0).
    Default: XOR of all sources. With ``"fn": name`` (a name in ``FUNCTIONS``) the node computes that function of
    its two links, XORed with the input if it reads one — a node of a random Boolean network."""
    if "fn" not in node:
        return 0x0096
    f, has_in, table = FUNCTIONS[node["fn"]], node["in"] is not None, 0
    for idx in range(8):
        bits = [idx >> j & 1 for j in range(3)]
        a, b = bits[has_in], bits[has_in + 1]
        table |= ((f >> (a | b << 1) & 1) ^ (bits[0] if has_in else 0)) << idx
    return table


def block(i: int, c: int) -> tuple[int, int, int]:
    """(Column, row, cell in the tile) of cell ``c`` (0 … 31) of the block that belongs to node ``i`` of a matched
    network: four tiles on top of each other, six blocks per column. Every node has its own block, so changing one
    link moves no other node (in the packed placement it shifts everything behind it)."""
    return COLUMNS[i // BLOCKS], ROWS[BLOCK_ROWS * (i % BLOCKS) + c // 8], c % 8


def line_cell(k: int, m: int, c: int) -> int:
    """The block cell of line cell ``c`` of a matched line with ``m`` cells into the node's source slot ``k``: the
    first line comes up to the node's table from below, the second from above, each ending right next to it."""
    return NODE_CELL - m + c if k == 0 else NODE_CELL + m - c


def wire_ns(a: tuple, b: tuple) -> float:
    """What the place-and-route tool states for a wire between two logic cells, from their distance in columns and
    rows: a formula fitted to 1,008 routed wires (error 0.24 ns rms, at most 1 ns)."""
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return 1.76 if max(dx, dy) <= 1 else 2.14 + 0.161 * dx + 0.154 * dy


def hop_ns(src: int, i: int, k: int, m: int) -> float:
    """The expected time from the output of node ``src`` to the output of node ``i`` on board C, through a matched
    line of ``m`` cells into source slot ``k``: the wire to the line, the line, the node's own table."""
    wire = wire_ns(block(src, NODE_CELL), block(i, line_cell(k, m, 0)))
    return LONG * wire + m * (TABLE_NS + SHORT_NS) + TABLE_NS


def nodes(variant: str) -> list[dict]:
    """The nodes as they are built: as described or, in a matched network, with every link's line replaced by the
    number of cells (2 … 15) whose expected time, times the variant's factor, comes closest to the one or two input
    bits the link stands for. A cell is about 2.7 ns, so a hop is at most about 1.3 ns off."""
    sp = spec(variant)
    if not sp.get("matched"):
        return sp["nodes"]
    if len(sp["nodes"]) > BLOCKS * len(COLUMNS):
        raise ValueError(f"{variant}: a matched network has at most {BLOCKS * len(COLUMNS)} nodes")
    out = []
    for i, node in enumerate(sp["nodes"]):
        if len(node["links"]) > 2:
            raise ValueError(f"{variant}: node {i}: a matched node has at most two links")
        built = []
        for k, lk in enumerate(node["links"]):
            src, n, nbuf, taps, extra = link(lk)
            if (n, nbuf, extra) not in ((3, 0, 1), (7, 0, 1)):
                raise ValueError(f"{variant}: node {i}: matched links are one or two input bits long, not {lk}")
            want = (1 if n == 3 else 2) * BIT_NS / sp["matched"]
            m = min(range(2, NODE_CELL + 1), key=lambda m, s=src, i=i, k=k, want=want: abs(hop_ns(s, i, k, m) - want))
            built.append((src, m // 2, 0, taps, m % 2))
        out.append(dict(node, links=built))
    return out


def wire_delays(variant: str, lut: float) -> list[tuple]:
    """For the timing simulation (``sim.py``), which knows lookup tables of ``lut`` ns but no wires: (cell name, rise,
    fall) of the first cell of every matched line, so much slower that the long wire in front of it is included.
    Without this a matched line, which is shorter because of that wire, would be too fast in the simulation."""
    if not spec(variant).get("matched"):
        return []
    out = []
    for i, node in enumerate(nodes(variant)):
        for k, lk in enumerate(node["links"]):
            wire = wire_ns(block(lk[0], NODE_CELL), block(i, line_cell(k, len(line_kinds(lk)), 0)))
            out.append((f"l{i}_{k}_0", lut + LONG * wire - SHORT_NS, lut + LONG * wire - SHORT_NS))
    return out


def layout(variant: str) -> tuple[dict, list]:
    """({cell name: (logic cell, truth table, inputs, output)}, [(source cell, reading cell, port)]) of every fixed
    lookup table and of the connections that close the network. Names: node ``x<i>``; line cell ``l<i>_<k>_<c>`` =
    cell c of the line into source slot k of node i."""
    sites, lines_first, matched = Sites(), spec(variant).get("lines_first", False), spec(variant).get("matched")

    def site(i: int, c: int) -> str:
        """Cell ``c`` of node ``i``'s block in a matched network, otherwise the next cell in packing order."""
        return "X{}/Y{}/lc{}".format(*block(i, c)) if matched else sites.next()

    cells, links = {}, []
    for i, node in enumerate(nodes(variant)):
        if node.get("newcol"):
            sites.new_column()
        ins = [f"uin[{node['in']}]"] if node["in"] is not None else []
        first = len(ins)
        for k, lk in enumerate(node["links"]):
            m = len(line_kinds(lk))
            ins.append(f"l{i}_{k}[{m - 1}]" if m else f"xo{lk[0]}")
        if len(ins) > 3:
            raise ValueError(f"node {i}: more than three sources")
        table = (node_table(node), ins + ["1'b0"] * (3 - len(ins)) + ["clear"], f"xo{i}")
        if not lines_first:  # the first variants: the node's table, then its delay lines
            cells[f"x{i}"] = (site(i, NODE_CELL), *table)
        for k, lk in enumerate(node["links"]):
            src, kd = lk[0], line_kinds(lk)
            for c, kind in enumerate(kd):
                prev, at = f"xo{src}" if c == 0 else f"l{i}_{k}[{c - 1}]", site(i, line_cell(k, len(kd), c))
                cells[f"l{i}_{k}_{c}"] = (at, 0xAAAA if kind == "b" else 0x5555, [prev], f"l{i}_{k}[{c}]")
                links.append((f"x{src}" if c == 0 else f"l{i}_{k}_{c - 1}", f"l{i}_{k}_{c}", "I0"))
            links.append((f"l{i}_{k}_{len(kd) - 1}" if kd else f"x{src}", f"x{i}", f"I{first + k}"))
        if lines_first:  # the delay lines, then the table right behind them: a chain's hops stay between neighbours
            cells[f"x{i}"] = (site(i, NODE_CELL), *table)
    return cells, links


def cells(variant: str) -> dict:
    """The fixed lookup tables (for the build's check)."""
    return layout(variant)[0]


def links(variant: str) -> list:
    """The connections the build checks."""
    return layout(variant)[1]


def signals(variant: str) -> list[tuple]:
    """The captured signals in capture order: (node, name, Verilog expression); an expression undoes the inversion
    of a point that lies after an odd number of inverters."""
    out = []
    for i, node in enumerate(nodes(variant)):
        out.append((i, "x", f"xo{i}"))
        for k, lk in enumerate(node["links"]):
            kd, own = line_kinds(lk), link(lk)[3]
            cnt = spec(variant)["taps"] if own is None else own
            for j in range(cnt if kd else 0):
                cell = max(1, round((j + 1) * len(kd) / cnt))
                inverted = sum(q == "i" for q in kd[:cell]) % 2
                out.append((i, f"l{k}c{cell}", ("~" if inverted else "") + f"l{i}_{k}[{cell - 1}]"))
    return out


def labels(variant: str) -> list[str]:
    """One human-readable label per node."""
    out, built = [], nodes(variant)
    for i, node in enumerate(spec(variant)["nodes"]):
        src = ""
        if node["in"] is not None:
            src = "input" + (f" {node['in']}" if spec(variant)["B"] > 1 else "") + " + "
        parts = [("own" if q == i else f"node {q}") + (f" after {n} el. ({nb} buf.)" if n else " directly")
                 for q, n, nb, *_ in node["links"]]  # fmt: skip
        if spec(variant).get("matched"):  # what a link stands for, and the length of the line chosen for it
            lengths = [len(line_kinds(lk)) for lk in built[i]["links"]]
            parts = [("own" if q == i else f"node {q}") + f" after {'1 bit' if n == 3 else '2 bits'} ({m} cells)"
                     for (q, n, *_), m in zip(node["links"], lengths)]  # fmt: skip
        out.append(f"node {i}: " + src + (f"{node['fn']}(" if "fn" in node else "") + ", ".join(parts)
                   + (")" if "fn" in node else ""))  # fmt: skip
    return out


def samples(variant: str) -> int:
    """Captured samples per signal."""
    return spec(variant)["S"]


def word_bits(variant: str) -> int:
    """Input steps of a go frame."""
    return spec(variant)["L"]


def channels(variant: str) -> int:
    """Input bits per step."""
    return spec(variant)["B"]


def verilog(variant: str) -> str:
    """The Verilog of one variant (module ``pulse_ring``, the name the build expects)."""
    sp = spec(variant)
    sig = signals(variant)
    n, s, b, w = len(sig), sp["S"], sp["B"], sp["B"] * sp["L"]
    if s > 256:
        raise ValueError("at most 256 samples (one block RAM address range)")
    cw = (w + 4).bit_length()
    L = [f"// XOR time-delay network, variant {variant}. GENERATED by pulse_decay/design5.py (see its docstring).",
         "// Drives only pin 27.",
         "module pulse_ring (input clk, input din, output dout);",
         "    wire clk48, osc48;",
         "    (* ROUTE_THROUGH_FABRIC = 1 *)",
         '    SB_HFOSC #(.CLKHF_DIV("0b00")) osc (.CLKHFPU(1\'b1), .CLKHFEN(1\'b1), .CLKHF(osc48));',
         "    SB_GB gb48 (.USER_SIGNAL_TO_GLOBAL_BUFFER(osc48), .GLOBAL_BUFFER_OUTPUT(clk48));",
         "    // the same oscillator through a second global buffer, for the two registers that drive the network",
         "    // (clear, uin): the place-and-route tool then sees the unclocked network as a path between two clocks,",
         "    // which it does not time, instead of as an impossible 48 MHz path that hides the shell's real ones",
         "    wire clk48b;",
         "    SB_GB gb48b (.USER_SIGNAL_TO_GLOBAL_BUFFER(osc48), .GLOBAL_BUFFER_OUTPUT(clk48b));",
         "    // ---- stream interface: pin 35 clocks one toggling register; its toggles mark the stream cycles",
         "    reg t35 = 0;",
         "    always @(posedge clk) t35 <= ~t35;",
         "    reg [2:0] cs = 0;",
         "    reg [1:0] ds = 0;",
         "    reg tick = 0, d = 0;",
         "    // ---- command frame: start bit, clear, go, read; after go = 1 the input sequence follows",
         "    //      (ph: 0 = waiting for a start bit, 1 = the three flags, 2 = the sequence)",
         "    reg [1:0] ph = 0, hc = 0;",
         f"    reg [{cw - 1}:0] wc = 0;",
         "    reg [2:0] hdr = 0;",
         "    reg clear_a = 1, clear = 1, rd = 0, go = 0, busy = 0;",
         f"    reg [{w - 1}:0] word = 0;",
         f"    reg [{b - 1}:0] uin = 0;",
         "    reg [7:0] k = 0, rs = 0;",
         f"    reg [{max(1, (n - 1).bit_length()) - 1}:0] rj = 0;",
         f"    reg [{n - 1}:0] sr = 0, rdata = 0;",
         f"    reg [{n - 1}:0] mem [0:255];",
         "    always @(posedge clk48) begin",
         "        cs <= {cs[1:0], t35};",
         "        ds <= {ds[0], din};",
         "        tick <= cs[1] ^ cs[2];",
         "        d <= ds[1];",
         "        go <= 0;",
         "        if (tick) begin",
         "            if (ph == 0) begin",
         "                if (d) ph <= 1;",
         "                hc <= 0;",
         "            end else if (ph == 1) begin",
         "                hdr <= {hdr[1:0], d};",
         "                hc <= hc + 1;",
         "                if (hc == 2) begin  // the read flag arrives; hdr[1] = clear, hdr[0] = go",
         "                    if (hdr[0]) begin",
         "                        ph <= 2;",
         f"                        wc <= {w - 1};",
         "                    end else begin",
         "                        clear_a <= hdr[1];",
         "                        rd <= d;",
         "                        ph <= 0;",
         "                    end",
         "                end",
         "            end else begin",
         f"                word <= {{d, word[{w - 1}:1]}};",
         "                wc <= wc - 1;",
         "                if (wc == 0) begin",
         "                    clear_a <= hdr[2];",
         "                    rd <= hdr[0];",
         "                    go <= 1;",
         "                    ph <= 0;",
         "                end",
         "            end",
         "        end",
         "        // ---- play the sequence and write the samples into block RAM",
         "        if (go) begin",
         "            busy <= 1;",
         "            k <= 0;",
         "            rs <= 0;",
         "            rj <= 0;",
         "        end",
         "        if (busy) begin",
         f"            word <= word >> {b};",
         "            mem[k] <= sr;",
         "            k <= k + 1;",
         f"            if (k == {s - 1}) busy <= 0;",
         "        end",
         "        // ---- readout: one bit per stream cycle, sample by sample",
         "        rdata <= mem[rs];",
         "        if (rd & tick & ~busy) begin",
         f"            if (rj == {n - 1}) begin",
         "                rj <= 0;",
         "                rs <= rs + 1;",
         "            end else rj <= rj + 1;",
         "        end",
         "    end",
         "    assign dout = rdata[rj];",
         ""]  # fmt: skip
    for i, node in enumerate(nodes(variant)):
        L.append(f"    wire xo{i};")
        L += [f"    wire [{len(line_kinds(lk)) - 1}:0] l{i}_{q};" for q, lk in enumerate(node["links"])
              if line_kinds(lk)]  # fmt: skip
    L.append("    // ---- the network: every lookup table fixed to its logic cell")
    for name, (bel, init, ins, out) in cells(variant).items():
        L.append(lut(name, bel, init, list(ins), out))
    L += [
        "    // ---- the registers that drive the network, on the second clock buffer",
        "    always @(posedge clk48b) begin",
        "        clear <= clear_a;",
        f"        uin <= busy ? word[{b - 1}:0] : {b}'d0;",
        "    end",
    ]
    L.append("    // ---- the captured signals, taken into a register of the 48 MHz clock")
    L.append("    always @(posedge clk48) sr <= {" + ", ".join(e for _, _, e in reversed(sig)) + "};")
    L += ["endmodule", ""]
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.write(verilog(sys.argv[1]))
