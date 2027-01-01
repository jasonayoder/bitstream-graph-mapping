#!/usr/bin/env python3
"""One bitstream, many networks: a Boolean-network reservoir whose wiring is chosen by a configuration register
("virtual reconfigurable circuit"; WORKLOG item 29, roadmap step 12).

    .venv312/bin/python pulse_decay/design6.py v1 > build/pulse_decay/v1.v          # normally called by build.py

Why: in ``design5`` every network is its own bitstream — the search (``evolve_res.py``) calls the toolchain for every
candidate (about a minute on three cores) and every build lays the wires between the nodes anew. Here the choices
that make a network are made inside ONE bitstream by multiplexers, set from a register that a command frame loads:
a candidate is a few hundred configuration bits at the start of a stream. No toolchain in the search, the same wires
for every candidate, the same bitstream on every board.

- **Node** i (as the nodes of ``design5.boolean_net``): a two-input function of two other nodes' outputs, XORed
  with the input bit if the node's input switch is on.
- **Per input** (two per node): a tree of multiplexers picks one of ``K`` **candidate** sources (fixed lists, drawn
  when the variant is defined; candidate 0 of a node's first input is always the node before it, so that a chain
  through all nodes can be configured for calibration); then the signal either goes on directly or through eight
  more lookup tables (one more input bit of delay), chosen by a second multiplexer.
- **Function**: three configuration bits f10, f01, f11 give the function's value for the inputs (1, 0), (0, 1),
  (1, 1); for (0, 0) it is 0 — the seven functions of ``design5.FUNCTIONS`` and the constant 0.
- **Delay**: multiplexer tree (log2 K tables), delay choice (1), function and ``pad`` cells — eight lookup tables
  per hop, about one input bit on this chip (2.6 ns per table, measured).
- **Two generations of the cell.** *First* (``v0``, ``v1``): plain multiplexers and buffers, and the function in
  three tables one after the other (``p`` = the part where exactly one input is 1, ``q`` = ``p`` or both inputs,
  ``x`` = XOR with the input bit). On the chip (calibration of 2027-01-01, ``analyze_chain.py``) one hop copies a
  signal exactly, but a signal copied from node to node thins out and is gone after about fifteen hops: eight
  tables in a row that all pass a rising edge more slowly than a falling one make every pulse shorter (the effect
  of journal 37), and ``q`` drops to 0 for a moment whenever the second input falls while the first is 1 (its two
  halves switch one table apart). *Second* (``v2``, ``v2s``; ``"balanced"`` in the variant): **every stage
  inverts** — multiplexers, delay choice, function, pad cells — so an edge travels alternately as a rising and as a
  falling one and the difference cancels, as in the inverter pairs of the delay lines; and the function is computed
  **side by side**: ``lo`` = its value if the second input is 0, ``hi`` = its value if it is 1 (both from the first
  input alone), and one table picks between them by the second input (which passes one inverter, ``n``, so that
  both inputs have the same depth) and XORs the input bit. Nothing switches one table apart any more.
- **Configuration register**: per node ``2 × (log2 K + 1) + 4`` bits — first input: source number (lowest bit
  first), delay; second input: the same; f10, f01, f11; input switch (``config_bits`` makes them from a network
  description). Loaded by a frame with the ``cfg`` flag while ``clear`` is 1; ``clear`` holds every function at
  constant 0, which is also how the network is forced to its fixed point (no table input needed for it).
- **Shell**: as ``design5`` (48 MHz oscillator, block-RAM capture of the node outputs, the registers that drive
  the network on a second clock buffer so that the tools time the shell alone), with a fourth frame flag.

The design drives only pin 27 (pins 26 and 35 are inputs)."""

from __future__ import annotations

import random
import sys

from design import lut
from design5 import FUNCTIONS, Sites

FUNCS = dict(FUNCTIONS, zero=0b0000)  # the node functions: truth tables indexed by a + 2 b
VARIANTS = {  # name -> nodes N, candidates per input K (a power of two), pad cells, samples S, input steps L;
    # "balanced": the second generation of the cell; "ring": candidates are ring neighbours (predictable, for the
    # tests); "candidates": use the candidate lists of this other variant (the same networks fit both); "seed": the
    # placement seed the build uses for this variant (v2: with seed 2 the shell reaches 58 MHz, with seed 1 only
    # the 52.8 MHz that the build asks for at least). Tables per hop: multiplexers + delay choice + function + pads.
    "v0": {"N": 4, "K": 2, "pad": 3, "S": 24, "L": 16, "ring": True},  # small, for the simulation: 1 + 1 + 3 + 3
    "v1": {"N": 24, "K": 8, "pad": 1, "S": 80, "L": 64},  # 3 + 1 + 3 + 1
    "v2s": {"N": 4, "K": 2, "pad": 4, "S": 24, "L": 16, "ring": True, "balanced": True},  # small: 1 + 1 + 2 + 4
    "v2": {"N": 24, "K": 8, "pad": 2, "S": 80, "L": 64, "balanced": True, "candidates": "v1", "seed": 2},
}


def spec(variant: str) -> dict:
    """The variant's parameters."""
    return VARIANTS[variant]


def seed(variant: str) -> int | None:
    """The placement seed this variant is built with, if it names one (``build.py`` then uses it, so that every
    tool that builds the variant gets the identical bitstream)."""
    return spec(variant).get("seed")


def candidates(variant: str) -> list[list[list[int]]]:
    """Per node and input the K candidate source nodes. The small variant: neighbours on a ring (predictable, for
    the tests); otherwise drawn at random (the same for the same variant), candidate 0 of the first input being the
    node before."""
    n, k = spec(variant)["N"], spec(variant)["K"]
    if spec(variant).get("ring"):
        return [[[(i - 1) % n, (i - 2) % n], [(i - 1) % n, (i - 3) % n]] for i in range(n)]
    rnd = random.Random(f"candidates {spec(variant).get('candidates', variant)}")
    out = []
    for i in range(n):
        first = [(i - 1) % n] + rnd.sample([j for j in range(n) if j != (i - 1) % n], k - 1)
        out.append([first, rnd.sample(range(n), k)])
    return out


def sel_bits(variant: str) -> int:
    """Configuration bits that choose one of the K candidates."""
    return spec(variant)["K"].bit_length() - 1


def node_bits(variant: str) -> int:
    """Configuration bits per node."""
    return 2 * (sel_bits(variant) + 1) + 4


def config_len(variant: str) -> int:
    """Length of the configuration register."""
    return spec(variant)["N"] * node_bits(variant)


def config_bits(variant: str, nodes: list) -> str:
    """The configuration (a string of 0/1, bit 0 first = the order in which the bits are sent) of a network given as
    in ``design5.boolean_net``: per node ``{"in": 0 or None, "fn": name, "links": [[source, elements, …], […]]}``
    with 3 elements = one bit of delay, 7 = two. A source that is not among the input's candidates is an error."""
    cand, lk, out = candidates(variant), sel_bits(variant), []
    if len(nodes) != spec(variant)["N"]:
        raise ValueError("wrong number of nodes")
    for i, node in enumerate(nodes):
        for k in (0, 1):
            src, el = node["links"][k][0], node["links"][k][1]
            if src not in cand[i][k]:
                raise ValueError(f"node {i} input {k}: node {src} is not a candidate ({cand[i][k]})")
            s = cand[i][k].index(src)
            out += [str(s >> j & 1) for j in range(lk)] + ["1" if el == 7 else "0"]
        f = FUNCS[node["fn"]]
        out += [str(f >> 1 & 1), str(f >> 2 & 1), str(f >> 3 & 1), "1" if node["in"] is not None else "0"]
    return "".join(out)


def random_net(variant: str, seed: int, n_in: int | None = None, functions=tuple(FUNCTIONS), two_bit: float = 0.3):
    """A random network that this variant can be configured as (sources drawn from the candidates)."""
    n, cand = spec(variant)["N"], candidates(variant)
    rnd = random.Random(f"vrc net {variant} {seed}")
    n_in = max(2, n // 6) if n_in is None else n_in
    return [{"in": 0 if i < n_in else None, "fn": rnd.choice(functions),
             "links": [[rnd.choice(cand[i][k]), 7 if rnd.random() < two_bit else 3] for k in (0, 1)]}
            for i in range(n)]  # fmt: skip


def table(fn, n_inputs: int) -> int:
    """The 16-entry truth table of ``fn`` over the first ``n_inputs`` inputs of a lookup table."""
    t = 0
    for idx in range(16):
        bits = [idx >> j & 1 for j in range(4)]
        t |= (1 if fn(*bits[:n_inputs]) else 0) << idx
    return t


MUX = 0x00CA  # inputs (d0, d1, s): s ? d1 : d0
T_P = table(lambda a, b, f10, f01: (a and not b and f10) or (not a and b and f01), 4)
T_Q = table(lambda p, a, b, f11: p or (a and b and f11), 4)
T_X = table(lambda q, ue: q != ue, 2)
# the second generation: every table inverts (a name ending in _N: the signal is carried inverted)
MUX_N = 0x0035  # inputs (d0, d1, s): not (s ? d1 : d0)
INV = 0x5555
T_LO_N = table(lambda a, f10: not (a and f10), 2)  # the function's value if the second input is 0, inverted
T_HI_N = table(lambda a, f01, f11: not (f11 if a else f01), 3)  # … if the second input is 1, inverted
T_XN = table(lambda lo_n, hi_n, b_n, ue: ((not lo_n) if b_n else (not hi_n)) != ue, 4)  # pick by b, XOR the input


def layout(variant: str) -> tuple[dict, list]:
    """({cell name: (logic cell, truth table, inputs, output)}, [(source cell, reading cell, port)]) of every fixed
    lookup table. Per node, in this order down the columns: per input the multiplexer tree (``m<i>_<k>_<level>_<j>``),
    the eight delay tables (``d<i>_<k>_<c>``) and the delay choice (``s<i>_<k>``); then the function (first
    generation ``p<i>``, ``q<i>``, ``x<i>``; second ``lo<i>``, ``hi<i>``, ``n<i>``, ``x<i>``) and the pad cells
    (``b<i>_<c>``). A node's output is its last table's. In the second generation every table inverts; that needs
    an odd number of multiplexer levels (K = 2 or 8) and an even number of pad cells to come out the right way up."""
    sp, cand, lk = spec(variant), candidates(variant), sel_bits(variant)
    n, pad, nb, bal = sp["N"], sp["pad"], node_bits(variant), bool(sp.get("balanced"))
    if bal and (lk % 2 == 0 or pad % 2):
        raise ValueError("a balanced variant needs an odd number of multiplexer levels and an even number of pads")
    mux = MUX_N if bal else MUX
    last = lambda i: f"b{i}_{pad - 1}" if pad else f"x{i}"  # noqa: E731  (the cell that drives node i's output)
    sites, cells, links = Sites(), {}, []
    for i in range(n):
        base = i * nb
        ins = []
        for k in (0, 1):
            cb = base + k * (lk + 1)  # this input's configuration bits: source number, then delay
            level = [(f"no[{c}]", last(c)) for c in cand[i][k]]  # (signal, driving cell)
            for lv in range(lk):
                nxt = []
                for j in range(len(level) // 2):
                    name = f"m{i}_{k}_{lv}_{j}"
                    (s0, c0), (s1, c1) = level[2 * j], level[2 * j + 1]
                    cells[name] = (sites.next(), mux, [s0, s1, f"cfgb[{cb + lv}]"], f"w_{name}")
                    links += [(c0, name, "I0"), (c1, name, "I1")]
                    nxt.append((f"w_{name}", name))
                level = nxt
            (msig, mcell), prev = level[0], level[0]
            for c in range(8):  # four inverter pairs: one more input bit of delay
                name = f"d{i}_{k}_{c}"
                cells[name] = (sites.next(), 0x5555, [prev[0]], f"w_{name}")
                links.append((prev[1], name, "I0"))
                prev = (f"w_{name}", name)
            name = f"s{i}_{k}"
            cells[name] = (sites.next(), mux, [msig, prev[0], f"cfgb[{cb + lk}]"], f"w_{name}")
            links += [(mcell, name, "I0"), (prev[1], name, "I1")]
            ins.append((f"w_{name}", name))
        fb = base + 2 * (lk + 1)  # f10, f01, f11, input switch
        (a, ca), (b, cbb) = ins
        xout = f"w_x{i}" if pad else f"no[{i}]"
        if bal:  # lo, hi and the inverted second input side by side, then one table that picks and XORs
            cells[f"lo{i}"] = (sites.next(), T_LO_N, [a, f"cfgb[{fb}]"], f"w_lo{i}")
            cells[f"hi{i}"] = (sites.next(), T_HI_N, [a, f"cfgb[{fb + 1}]", f"cfgb[{fb + 2}]"], f"w_hi{i}")
            cells[f"n{i}"] = (sites.next(), INV, [b], f"w_n{i}")
            cells[f"x{i}"] = (sites.next(), T_XN, [f"w_lo{i}", f"w_hi{i}", f"w_n{i}", f"ue[{i}]"], xout)
            links += [(ca, f"lo{i}", "I0"), (ca, f"hi{i}", "I0"), (cbb, f"n{i}", "I0"), (f"lo{i}", f"x{i}", "I0"),
                      (f"hi{i}", f"x{i}", "I1"), (f"n{i}", f"x{i}", "I2")]  # fmt: skip
        else:
            cells[f"p{i}"] = (sites.next(), T_P, [a, b, f"cfgb[{fb}]", f"cfgb[{fb + 1}]"], f"w_p{i}")
            cells[f"q{i}"] = (sites.next(), T_Q, [f"w_p{i}", a, b, f"cfgb[{fb + 2}]"], f"w_q{i}")
            cells[f"x{i}"] = (sites.next(), T_X, [f"w_q{i}", f"ue[{i}]"], xout)
            links += [(ca, f"p{i}", "I0"), (cbb, f"p{i}", "I1"), (f"p{i}", f"q{i}", "I0"), (ca, f"q{i}", "I1"),
                      (cbb, f"q{i}", "I2"), (f"q{i}", f"x{i}", "I0")]  # fmt: skip
        prev = (f"w_x{i}", f"x{i}")
        for c in range(pad):
            name = f"b{i}_{c}"
            cells[name] = (sites.next(), INV if bal else 0xAAAA, [prev[0]],
                           f"no[{i}]" if c == pad - 1 else f"w_{name}")  # fmt: skip
            links.append((prev[1], name, "I0"))
            prev = (f"w_{name}", name)
    return cells, links


def cells(variant: str) -> dict:
    """The fixed lookup tables (for the build's check)."""
    return layout(variant)[0]


def links(variant: str) -> list:
    """The connections the build checks."""
    return layout(variant)[1]


def signals(variant: str) -> list[tuple]:
    """The captured signals: every node's output."""
    return [(i, "x", f"no[{i}]") for i in range(spec(variant)["N"])]


def labels(variant: str) -> list[str]:
    """One label per node (what a node computes depends on the configuration)."""
    return [f"node {i}" for i in range(spec(variant)["N"])]


def samples(variant: str) -> int:
    """Captured samples per signal."""
    return spec(variant)["S"]


def word_bits(variant: str) -> int:
    """Input steps of a go frame."""
    return spec(variant)["L"]


def verilog(variant: str) -> str:
    """The Verilog of one variant (module ``pulse_ring``, the name the build expects)."""
    sp, nb, lk = spec(variant), node_bits(variant), sel_bits(variant)
    n, s, w, nc = sp["N"], sp["S"], sp["L"], config_len(variant)
    cw = (max(w, nc) + 4).bit_length()
    fn_bits = [i * nb + 2 * (lk + 1) + j for i in range(n) for j in range(3)]  # held at 0 while clear
    L = [f"// Configurable Boolean-network reservoir, variant {variant}. GENERATED by pulse_decay/design6.py (see",
         "// its docstring). Drives only pin 27.",
         "module pulse_ring (input clk, input din, output dout);",
         "    wire clk48, clk48b, osc48;",
         "    (* ROUTE_THROUGH_FABRIC = 1 *)",
         '    SB_HFOSC #(.CLKHF_DIV("0b00")) osc (.CLKHFPU(1\'b1), .CLKHFEN(1\'b1), .CLKHF(osc48));',
         "    SB_GB gb48 (.USER_SIGNAL_TO_GLOBAL_BUFFER(osc48), .GLOBAL_BUFFER_OUTPUT(clk48));",
         "    SB_GB gb48b (.USER_SIGNAL_TO_GLOBAL_BUFFER(osc48), .GLOBAL_BUFFER_OUTPUT(clk48b));",
         "    // ---- stream interface: pin 35 clocks one toggling register; its toggles mark the stream cycles",
         "    reg t35 = 0;",
         "    always @(posedge clk) t35 <= ~t35;",
         "    reg [2:0] cs = 0;",
         "    reg [1:0] ds = 0;",
         "    reg tick = 0, d = 0;",
         "    // ---- command frame: start bit, clear, go, read, cfg; after cfg = 1 the configuration follows, after",
         "    //      go = 1 the input sequence (ph: 0 = waiting, 1 = the four flags, 2 = sequence, 3 = configuration)",
         "    reg [1:0] ph = 0, hc = 0;",
         f"    reg [{cw - 1}:0] wc = 0;",
         "    reg [3:0] hdr = 0;",
         "    reg clear_a = 1, rd = 0, go = 0, busy = 0;",
         f"    reg [{w - 1}:0] word = 0;",
         f"    reg [{nc - 1}:0] cfg = 0, cfgb = 0;",
         f"    reg [{n - 1}:0] ue = 0;",
         "    reg [7:0] k = 0, rs = 0;",
         f"    reg [{max(1, (n - 1).bit_length()) - 1}:0] rj = 0;",
         f"    reg [{n - 1}:0] sr = 0, rdata = 0;",
         f"    reg [{n - 1}:0] mem [0:255];",
         f"    wire [{n - 1}:0] no;",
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
         "                hdr <= {hdr[2:0], d};",
         "                hc <= hc + 1;",
         "                if (hc == 3) begin  // the cfg flag arrives; hdr[2] = clear, hdr[1] = go, hdr[0] = read",
         "                    if (d) begin",
         "                        ph <= 3;",
         f"                        wc <= {nc - 1};",
         "                    end else if (hdr[1]) begin",
         "                        ph <= 2;",
         f"                        wc <= {w - 1};",
         "                    end else begin",
         "                        clear_a <= hdr[2];",
         "                        rd <= hdr[0];",
         "                        ph <= 0;",
         "                    end",
         "                end",
         "            end else begin  // hdr is now {clear, go, read, cfg}",
         f"                if (ph == 2) word <= {{d, word[{w - 1}:1]}};",
         f"                else cfg <= {{d, cfg[{nc - 1}:1]}};",
         "                wc <= wc - 1;",
         "                if (wc == 0) begin",
         "                    clear_a <= hdr[3];",
         "                    rd <= hdr[1];",
         "                    go <= (ph == 2);",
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
         "            word <= word >> 1;",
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
         "        sr <= no;",
         "    end",
         "    assign dout = rdata[rj];",
         "    // ---- the registers that drive the network, on the second clock buffer: the configuration (function",
         "    //      bits held at 0 while clear: every node is then constant 0) and each node's input bit",
         "    always @(posedge clk48b) begin",
         "        cfgb <= cfg;"]  # fmt: skip
    L += [f"        cfgb[{j}] <= cfg[{j}] & ~clear_a;" for j in fn_bits]
    L += [f"        ue[{i}] <= busy & word[0] & cfg[{i * nb + nb - 1}];" for i in range(n)]
    L.append("    end")
    cl = cells(variant)
    wires = sorted({out for _, _, _, out in cl.values() if out.startswith("w_")})
    L += [f"    wire {x};" for x in wires]
    L.append("    // ---- the network: every lookup table fixed to its logic cell")
    for name, (bel, init, ins, out) in cl.items():
        L.append(lut(name, bel, init, list(ins), out))
    L += ["endmodule", ""]
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.write(verilog(sys.argv[1]))
