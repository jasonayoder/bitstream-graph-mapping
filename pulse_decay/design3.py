#!/usr/bin/env python3
"""The pulse-ring reservoir probe: the Phase 1 ring driven by an input bit stream and read out every cycle
(WORKLOG item 26, ``PLAN_RESERVOIR.md``).

    .venv312/bin/python pulse_decay/design3.py r1 > build/pulse_decay/r1.v          # normally called by build.py

Why: reservoir computing needs a system whose state is a fading memory of its recent input and that can be read out
at every step. Phase 1 showed that the ring's memory of a pulse is tunable (the mix) from two laps to millions. This
design feeds the ring one input bit per stream cycle and reports, per cycle, one chosen feature of the pulses that
circulated during that cycle. What it keeps from ``design2.py``: the 9-stage ring with six switchable detours (same
logic cells and far buffers as variant ``p1a``), the pulse-width chain, the width-comparator chain. New:

- **Run mode.** A command frame (start bit, then ``clear``, ``run``, ``pol``, ``wsel`` (3), ``mix`` (6), ``sel`` (4))
  with ``run`` = 1 starts run mode, which lasts until the board reloads the FPGA (the runner does that for every
  stream). In run mode every input bit is data: a 1 toggles ``T``; the pulse generator fires on every change of
  ``T`` (pulse k = (d0 xor d[tap k]) & (wsel == k), ``d0`` = ``T``), so **a 1 injects one pulse, a 0 nothing**.
- **Injection by XOR.** Stage 0 is ``clear ? pol : previous xor pulse``: into an idle stretch of the ring the pulse
  is written, onto a passing pulse (or a ring that has filled up) it cuts a gap. Why not OR as in Phases 0 and 1:
  the simulation showed that with a stream of inputs the pulses merge until the ring is full, and a full ring of
  buffers stays full for ever — the reservoir would latch. With XOR every input changes the ring, and where high
  pulses shrink (below balance) gaps grow, so a filled ring drains back to idle.
- **Features, one bit per cycle.** Nine event flags: flag k (0–7) is set if, during the cycle, a pulse wider than
  comparator k's delay passed the ring's tap; flag 8 ("alive") if any pulse passed. Feature 9 is the ring's level at
  the clock edge (idle level, or stuck at the other level once the ring has filled). ``sel`` chooses which feature is
  sent on pin 27; to get all ten, the runner replays the same input ten times.
- **No dead time, no race.** There are two banks of flags; a phase bit that toggles every cycle lets one bank collect
  for a whole cycle while the other is held in reset. At the clock edge the collecting bank is copied to the output
  register, and only after that (a register's delay later) does the phase bit put it into reset.

Timing: the input bit of stream cycle c acts at that cycle's clock edge; the events of cycle c are on pin 27 during
cycle c + 1 (``frames3.py``). The design drives only pin 27 (pins 26 and 35 are inputs)."""

from __future__ import annotations

import sys

from design import CHAIN, TAPS, chain_bels, lut
from design2 import DETOUR_STAGES, E_CHAIN, E_TAPS, RING, e_bels, links, ring_bels  # noqa: F401  (links: build check)

FRAME_BITS = 16
FEATURES = ("w0", "w1", "w2", "w3", "w4", "w5", "w6", "w7", "alive", "level")  # the values of ``sel``
VARIANTS = {  # name -> the tile of each detour's far buffer (as design2's p1a)
    "r1": ((9, 13), (9, 16), (9, 22), (13, 10), (18, 10), (23, 29)),
}


def cells(variant: str) -> dict:
    """{cell name: (logic cell, truth table, input signals, output signal)} of every fixed lookup table."""
    far, rb, cb, eb = VARIANTS[variant], ring_bels(), chain_bels(), e_bels()
    tap = RING // 2
    c = {"r0": (rb[0], 0xF606, [f"r[{RING - 1}]", "pulse", "clear", "pol"], "r[0]"),  # clear ? pol : prev ^ pulse
         "d0": (cb[0], 0xAAAA, ["T"], "d[0]"),
         "e0": (eb[0], 0xAAAA, [f"r[{tap}]"], "e[0]"),
         "por_lo": ("X15/Y11/lc0", 0xFFFE, ["p[0]", "p[1]", "p[2]", "p[3]"], "p_lo"),
         "por_hi": ("X15/Y11/lc1", 0xFFFE, ["p[4]", "p[5]", "p[6]", "p[7]"], "p_hi"),
         "por": ("X15/Y11/lc2", 0xEEEE, ["p_lo", "p_hi"], "pulse")}  # fmt: skip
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
    for k, t in enumerate(TAPS):  # pulse of width step k on every change of d0: (d0 xor d[t]) & enable
        c[f"pg{k}"] = (f"X15/Y10/lc{k}", 0x0060, ["d[0]", f"d[{t}]", f"en{k}"], f"p[{k}]")
    for k, t in enumerate(E_TAPS):  # width comparator k: pol ? ~e0 & ~e[t] : e0 & e[t]
        c[f"cmp{k}"] = (f"X12/Y10/lc{k}", 0x0018, ["e[0]", f"e[{t}]", "pol"], f"ev[{k}]")
    return c


def verilog(variant: str) -> str:
    """The Verilog of one variant (module ``pulse_ring``)."""
    tap, fb = RING // 2, FRAME_BITS
    L = [f"// pulse_ring (reservoir probe), variant {variant}. GENERATED by pulse_decay/design3.py (see its",
         "// docstring). Drives only pin 27.",
         "module pulse_ring (input clk, input din, output dout);",
         "    // ---- command frame: start bit, then clear run pol wsel[2:0] mix[5:0] sel[3:0]; in run mode every",
         "    //      input bit is data (a 1 toggles T, which injects one pulse)",
         "    reg [4:0] cnt = 0;",
         f"    reg [{fb - 2}:0] sh = 0;",
         "    reg clear = 0, run = 0, pol = 0, T = 0, ph = 0, s = 0;",
         "    reg [2:0] wsel = 0;",
         "    reg [5:0] mix = 0;",
         "    reg [3:0] sel = 0;",
         "    wire feat;",
         "    always @(posedge clk) begin",
         "        ph <= ~ph;",
         "        s <= feat;",
         "        if (run) begin",
         "            if (din) T <= ~T;",
         "        end else if (cnt == 0) begin",
         "            if (din) cnt <= 1;",
         "        end else begin",
         f"            sh <= {{sh[{fb - 3}:0], din}};",
         f"            if (cnt == {fb}) begin",
         "                {clear, run, pol} <= sh[14:12];",
         "                wsel <= sh[11:9];",
         "                mix <= sh[8:3];",
         "                sel <= {sh[2:0], din};",
         "                cnt <= 0;",
         "            end else cnt <= cnt + 1;",
         "        end",
         "    end",
         "    assign dout = s;",
         "",
         f"    wire [{CHAIN}:0] d;",
         f"    wire [{E_CHAIN}:0] e;",
         f"    wire [{RING - 1}:0] r;",
         "    wire [7:0] p;",
         "    wire [8:0] ev;",
         "    wire [5:0] fw;",
         "    wire p_lo, p_hi, pulse;",
         "    assign ev[8] = pol ? ~e[0] : e[0];  // any pulse passing the tap"]  # fmt: skip
    L += [f"    wire en{k} = (wsel == {k});" for k in range(8)]
    L.append("    // ---- every fixed lookup table (ring, detours, delay chains, pulse gates, comparators)")
    for name, (bel, init, ins, out) in cells(variant).items():
        L.append(lut(name, bel, init, list(ins), out))
    L += ["",
          "    // ---- event flags in two banks: A collects while ph = 1, B while ph = 0; the other is in reset",
          "    wire [8:0] fa, fb;",
          "    genvar k;",
          "    generate for (k = 0; k < 9; k = k + 1) begin : flag",
          "        reg a = 0, b = 0;",
          "        always @(posedge ev[k] or negedge ph) if (!ph) a <= 0; else a <= 1;",
          "        always @(posedge ev[k] or posedge ph) if (ph) b <= 0; else b <= 1;",
          "        assign fa[k] = a;",
          "        assign fb[k] = b;",
          "    end endgenerate",
          "    wire [8:0] fcur = ph ? fa : fb;  // the bank that collected during the cycle now ending",
          f"    assign feat = sel == 9 ? r[{tap}] : sel < 9 ? fcur[sel] : 1'b0;",
          "endmodule", ""]  # fmt: skip
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.write(verilog(sys.argv[1]))
