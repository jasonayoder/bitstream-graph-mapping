#!/usr/bin/env python3
"""The Phase 1 pulse-ring design: a ring whose mix of compact and long-wire stages is chosen at run time, with
width counters and switchable aggressors (WORKLOG item 23, ``PLAN_PHASE1.md``).

    .venv312/bin/python pulse_decay/design2.py p1a > build/pulse_decay/p1a.v        # normally called by build.py

Why one design: nextpnr chooses the wires, so only conditions selected at run time inside ONE bitstream share the
same wires and can be compared exactly. Built on Phase 0's design (``design.py``: command frames, on-chip pulse
generator, injection stage, ripple lap counter, calibration and lap mode); new here:

- **Detours (the mix).** The ring has 9 stages in consecutive logic cells. Six of them (``DETOUR_STAGES``) are
  selectors: with its mix bit 0 a selector copies the previous stage (a compact stage); with 1 it takes the previous
  stage's signal through a far-away buffer and back (two long wires and one more lookup table). Phase 0: compact
  stages shrink high pulses, long wires grow them — so the mix bits move the ring from shrinking towards growing, in
  64 combinations. The far buffers sit at different distances (``VARIANTS``) to give steps of different size.
- **Width counters.** ``e0`` copies the ring's tap; ``e1 … e8`` delay it; comparator k passes the overlap of ``e0``
  and its copy delayed by ``E_TAPS[k]`` stages (for low pulses: the overlap of the gaps), which exists only while the
  pulse is wider than that delay; each comparator clocks its own 16-bit ripple counter. A pulse changes monotonically,
  so counter k holds the number of laps the pulse was wider than delay k: one trial gives the width-against-lap curve.
- **Width calibration (``cale`` = 1):** ``e0`` becomes the inverse of the selected e tap, so that chain oscillates
  (half period = the tap's delay + a constant) and the lap counter, which counts ``e0``, measures it.
- **Aggressors.** Two banks of 16 three-stage ring oscillators that run only while their enable bit is 1: ``near``
  in the tiles beside the ring, ``far`` in the opposite corner. They drive nothing else.
- **Command frame:** a start bit, then 18 bits, most significant first: ``clear``, ``crst``, ``trig``, ``capture``,
  ``pol``, ``wsel`` (3), ``cal``, ``cale``, ``mix`` (6), ``aggn``, ``aggf``. **Readout** on ``capture``: the ring level,
  the 24-bit lap count, then the eight width counters (counter 7 first), 16 bits each, most significant bit first.

The design drives only pin 27 (pins 26 and 35 are inputs)."""

from __future__ import annotations

import sys

from design import CHAIN, COUNTER_BITS, TAPS, chain_bels, lut

RING = 9
DETOUR_STAGES = (1, 2, 3, 5, 6, 7)  # ring stages that are selectors; mix bit i belongs to DETOUR_STAGES[i]
E_TAPS = (1, 2, 3, 4, 5, 6, 7, 8)  # delay stages of the eight width comparators (all well below one lap: a
# comparator whose delay is near the lap time would catch the NEXT lap's pulse)
E_CHAIN = max(E_TAPS)
WIDTH_BITS = 16
FRAME_BITS = 18
READ_BITS = 1 + COUNTER_BITS + 8 * WIDTH_BITS
N_AGG = 16
VARIANTS = {  # name -> the tile of each detour's far buffer (ring at X9/Y10): graded distances
    "p1a": ((9, 13), (9, 16), (9, 22), (13, 10), (18, 10), (23, 29)),
    "p1b": ((9, 12), (10, 13), (11, 14), (12, 12), (9, 14), (13, 13)),  # all near: finer steps
}
AGG_TILES = {
    "near": [(x, y) for x in (8, 10) for y in (10, 11, 12)],
    "far": [(x, y) for x in (22, 23) for y in (26, 27, 28)],
}


def ring_bels() -> list[str]:
    """The logic cells of the nine ring stages (as Phase 0's compact 9-stage ring)."""
    return [f"X9/Y{10 + i // 8}/lc{i % 8}" for i in range(RING)]


def e_bels() -> list[str]:
    """The logic cells of e0 … e8: consecutive cells from X11/Y10."""
    return [f"X11/Y{10 + i // 8}/lc{i % 8}" for i in range(E_CHAIN + 1)]


def agg_bels(bank: str) -> list[str]:
    """The 48 logic cells of an aggressor bank (16 rings of 3)."""
    return [f"X{x}/Y{y}/lc{z}" for x, y in AGG_TILES[bank] for z in range(8)]


def cells(variant: str) -> dict:
    """{cell name: (logic cell, truth table, input signals, output signal)} of every fixed lookup table."""
    far, rb, cb, eb = VARIANTS[variant], ring_bels(), chain_bels(), e_bels()
    tap = RING // 2
    c = {"r0": (rb[0], 0x724E, [f"r[{RING - 1}]", "pulse", "clear", "pol"], "r[0]"),
         "d0": (cb[0], 0x003A, ["trig", "dsel", "cal"], "d[0]"),
         "e0": (eb[0], 0x003A, [f"r[{tap}]", "esel", "cale"], "e[0]"),
         "cclk_lut": ("X12/Y11/lc0", 0xAACA, ["e[0]", "d[0]", "cal", "trig"], "cclk"),
         "por_lo": ("X15/Y11/lc0", 0xFFFE, ["p[0]", "p[1]", "p[2]", "p[3]"], "p_lo"),
         "por_hi": ("X15/Y11/lc1", 0xFFFE, ["p[4]", "p[5]", "p[6]", "p[7]"], "p_hi"),
         "por": ("X15/Y11/lc2", 0xFEEE, ["p_lo", "p_hi", "cal", "trig"], "pulse")}  # fmt: skip
    for i in range(1, RING):
        if i in DETOUR_STAGES:
            k = DETOUR_STAGES.index(i)
            x, y = far[k]
            c[f"f{k}"] = (f"X{x}/Y{y}/lc0", 0xAAAA, [f"r[{i - 1}]"], f"fw[{k}]")
            c[f"r{i}"] = (rb[i], 0x00CA, [f"r[{i - 1}]", f"fw[{k}]", f"mix[{k}]"], f"r[{i}]")  # mix ? far : previous
        else:
            c[f"r{i}"] = (rb[i], 0xAAAA, [f"r[{i - 1}]"], f"r[{i}]")
    for i in range(1, CHAIN + 1):
        c[f"d{i}"] = (cb[i], 0xAAAA, [f"d[{i - 1}]"], f"d[{i}]")
    for i in range(1, E_CHAIN + 1):
        c[f"e{i}"] = (eb[i], 0xAAAA, [f"e[{i - 1}]"], f"e[{i}]")
    for k, t in enumerate(TAPS):  # pulse of width step k: d0 & ~d[t] & enable
        c[f"pg{k}"] = (f"X15/Y10/lc{k}", 0x0020, ["d[0]", f"d[{t}]", f"en{k}"], f"p[{k}]")
    for k, t in enumerate(E_TAPS):  # width comparator k: pol ? ~e0 & ~e[t] : e0 & e[t]
        c[f"cmp{k}"] = (f"X12/Y10/lc{k}", 0x0018, ["e[0]", f"e[{t}]", "pol"], f"wclk[{k}]")
    for bank, en in (("near", "aggn"), ("far", "aggf")):
        ab = agg_bels(bank)
        for i in range(N_AGG):  # a three-stage ring: a0 = enable & ~a2, a1 = a0, a2 = a1
            s = f"ag{bank[0]}"
            c[f"{s}{i}_0"] = (ab[3 * i], 0x0002, [en, f"{s}{i}[2]"], f"{s}{i}[0]")
            c[f"{s}{i}_1"] = (ab[3 * i + 1], 0xAAAA, [f"{s}{i}[0]"], f"{s}{i}[1]")
            c[f"{s}{i}_2"] = (ab[3 * i + 2], 0xAAAA, [f"{s}{i}[1]"], f"{s}{i}[2]")
    return c


def links(variant: str) -> list[tuple]:
    """(source cell, reading cell, input port) of the connections that close the ring through every mix."""
    out = [(f"r{RING - 1}", "r0", "I0")]
    for i in range(1, RING):
        out.append((f"r{i - 1}", f"r{i}", "I0"))
        if i in DETOUR_STAGES:
            k = DETOUR_STAGES.index(i)
            out += [(f"r{i - 1}", f"f{k}", "I0"), (f"f{k}", f"r{i}", "I1")]
    return out


def verilog(variant: str) -> str:
    """The Verilog of one variant (module ``pulse_ring``)."""
    tap = RING // 2
    fb = FRAME_BITS
    L = [f"// pulse_ring (Phase 1), variant {variant}. GENERATED by pulse_decay/design2.py (see its docstring).",
         "// Drives only pin 27.",
         "module pulse_ring (input clk, input din, output dout);",
         "    // ---- command frames: start bit, then clear crst trig capture pol wsel[2:0] cal cale mix[5:0]",
         "    //      aggn aggf (system clock)",
         "    reg [4:0] cnt = 0;",
         f"    reg [{fb - 2}:0] sh = 0;",
         "    reg clear = 0, crst = 0, trig = 0, pol = 0, cal = 0, cale = 0, aggn = 0, aggf = 0, cap = 0;",
         "    reg [2:0] wsel = 0;",
         "    reg [5:0] mix = 0;",
         f"    reg [{READ_BITS - 1}:0] ro = 0;",
         f"    wire [{COUNTER_BITS - 1}:0] count;",
         f"    wire [{8 * WIDTH_BITS - 1}:0] widths;",
         "    wire level;",
         "    always @(posedge clk) begin",
         "        cap <= 0;",
         "        if (cnt == 0) begin",
         "            if (din) cnt <= 1;",
         "        end else begin",
         f"            sh <= {{sh[{fb - 3}:0], din}};",
         f"            if (cnt == {fb}) begin",
         "                {clear, crst, trig} <= sh[16:14];",
         "                cap <= sh[13];",
         "                pol <= sh[12];",
         "                wsel <= sh[11:9];",
         "                {cal, cale} <= sh[8:7];",
         "                mix <= sh[6:1];",
         "                aggn <= sh[0];",
         "                aggf <= din;",
         "                cnt <= 0;",
         "            end else cnt <= cnt + 1;",
         "        end",
         f"        ro <= cap ? {{level, count, widths}} : {{ro[{READ_BITS - 2}:0], 1'b0}};",
         "    end",
         f"    assign dout = ro[{READ_BITS - 1}];",
         "",
         f"    wire [{CHAIN}:0] d;",
         f"    wire [{E_CHAIN}:0] e;",
         f"    wire [{RING - 1}:0] r;",
         "    wire [7:0] p, wclk;",
         "    wire [5:0] fw;",
         "    wire dsel, esel, p_lo, p_hi, pulse, cclk;",
         "    assign dsel = " + " : ".join(f"wsel == {k} ? d[{t}]" for k, t in enumerate(TAPS[:-1]))
         + f" : d[{TAPS[-1]}];",
         "    assign esel = " + " : ".join(f"wsel == {k} ? e[{t}]" for k, t in enumerate(E_TAPS[:-1]))
         + f" : e[{E_TAPS[-1]}];",
         f"    assign level = r[{tap}];"]  # fmt: skip
    L += [f"    wire en{k} = (wsel == {k}) & ~cal;" for k in range(8)]
    for bank in ("n", "f"):
        L += [f"    wire [2:0] ag{bank}{i};" for i in range(N_AGG)]
    L.append("    // ---- every fixed lookup table (ring, detours, delay chains, pulse gates, comparators, aggressors)")
    for name, (bel, init, ins, out) in cells(variant).items():
        L.append(lut(name, bel, init, list(ins), out))
    L += ["",
          "    // ---- lap counter (ripple chain, clocked by e0 = the ring tap; calibration: d0)",
          f"    reg [{COUNTER_BITS - 1}:0] q = 0;",
          "    assign count = q;",
          "    always @(posedge cclk or posedge crst) if (crst) q[0] <= 0; else q[0] <= ~q[0];",
          "    genvar i, k;",
          f"    generate for (i = 1; i < {COUNTER_BITS}; i = i + 1) begin : ripple",
          "        always @(negedge q[i-1] or posedge crst) if (crst) q[i] <= 0; else q[i] <= ~q[i];",
          "    end endgenerate",
          "    // ---- width counters: counter k counts the laps in which the pulse was wider than delay k",
          "    generate for (k = 0; k < 8; k = k + 1) begin : wcount",
          f"        reg [{WIDTH_BITS - 1}:0] w = 0;",
          "        always @(posedge wclk[k] or posedge crst) if (crst) w[0] <= 0; else w[0] <= ~w[0];",
          f"        for (i = 1; i < {WIDTH_BITS}; i = i + 1) begin : wr",
          "            always @(negedge w[i-1] or posedge crst) if (crst) w[i] <= 0; else w[i] <= ~w[i];",
          "        end",
          f"        assign widths[k*{WIDTH_BITS} +: {WIDTH_BITS}] = w;",
          "    end endgenerate",
          "endmodule", ""]  # fmt: skip
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.write(verilog(sys.argv[1]))
