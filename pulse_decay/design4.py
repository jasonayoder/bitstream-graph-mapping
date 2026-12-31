#!/usr/bin/env python3
"""A reservoir after Haynes et al. 2015: one XOR node with two time-delay feedback lines, unclocked, several copies
with different delays side by side (WORKLOG item 26, ``RESERVOIR_NOTES.md``).

    .venv312/bin/python pulse_decay/design4.py x1 > build/pulse_decay/x1.v          # normally called by build.py

Why: the user asked for a reservoir "capable of performing that same type of functionality as the first autonomous
boolean network paper" (N. D. Haynes, M. C. Soriano, D. P. Rosin, I. Fischer, D. J. Gauthier, "Reservoir computing
with a single time-delay autonomous Boolean node", Phys. Rev. E 91, 020801, 2015). That paper's circuit: a logic
element computing XOR of the input and of its own output delayed by T1 and by T2; an input word of a few bits kicks
it out of its fixed point 0 into a long complex transient that is repeatable for a while (the "consistency window")
and from which linear classifiers can tell which word was sent, long after the word has ended. This design rebuilds
that circuit on the iCE40, scaled to this chip's speed:

- **A reservoir** = node ``x = clear ? 0 : in xor a xor b`` (one lookup table), where ``a`` and ``b`` are ``x``
  after delay line 1 and delay line 2. A delay line is a chain of **delay elements**, each two lookup tables in
  consecutive logic cells: a pair of inverters (as in the paper: the second inverter undoes the first one's
  difference between rising and falling edges) or, for chosen elements, a pair of plain buffers (which keeps that
  difference: this project's Phase 0/1 result is that it erodes pulses — the knob for how fast the transient fades).
- **Several reservoirs** (``VARIANTS``: per reservoir the number of elements in line 1 and 2 and how many of them
  are buffer pairs) get the same input at the same time: one experiment tests several delay settings.
- **Clocked shell (the chip's own 48 MHz oscillator, SB_HFOSC).** The stream interface (pin 35 clock, pin 26 data,
  pin 27 output; 1 MHz) is synchronised into the 48 MHz clock (pin 35 only clocks one toggling register, so that
  it stays a pure clock input as the pin check expects; the toggles mark the stream cycles). Command frame: start
  bit, then ``clear``, ``go``, ``read`` and the word bits (five, or as many as ``WORD_BITS_OF`` gives the variant:
  the ``y`` variants take a whole input sequence). ``go`` releases the node (if ``clear`` goes to 0 in the same
  frame) and plays the word into the reservoirs, one per 48 MHz cycle (20.8 ns), first bit first, then 0 for ever
  — the paper's non-return-to-zero word at 400 MHz, scaled by the ratio of the gate delays. From the first bit
  on, ``S`` samples of ``K`` signals per reservoir are captured, one per 48 MHz cycle: the node's output and either
  three early points of delay line 1 (the output about 5, 10, 15 ns earlier — finer time resolution than the clock
  gives) or, for the variants in ``SPREAD``, points spread evenly along both delay lines.
- **Readout:** ``read`` puts the captured bits on pin 27, one per stream cycle (``frames4.py`` has the order).

The design drives only pin 27 (pins 26 and 35 are inputs)."""

from __future__ import annotations

import sys

from design import lut

# variants with a long input word (default: 5 bits)
WORD_BITS_OF = {"y0": 12, **{f"y{i}": 64 for i in range(1, 20)}}
COLUMNS = (2, 4, 8, 10, 12, 14, 16, 20)  # a reservoir uses this logic column for line 1 and the next for line 2
Y0 = 4  # first row of the delay lines; the node sits one row below
VARIANTS = {  # name -> (reservoirs [(N1, N2, buffer pairs in line 1, in line 2)], samples S, signals K)
    "x0": ([(5, 3, 0, 0)], 12, 2),  # small, for the simulation
    "x1": ([(20, 7, 0, 0), (8, 11, 0, 0), (17, 18, 0, 0), (13, 9, 0, 0)], 128, 4),  # the paper's delay pairs
    "x2": ([(20, 7, 0, 0), (20, 7, 5, 2), (20, 7, 10, 4), (20, 7, 20, 7)], 128, 4),  # one pair, graded asymmetry
    "y0": ([(5, 3, 1, 0)], 20, 2),  # small, long word, for the simulation
    "y1": ([(20, 7, 5, 2), (17, 18, 4, 4), (13, 9, 3, 2), (17, 18, 0, 0)], 96, 4),  # streaming: three fading, one not
    # streaming with strong fading (half or all elements buffer pairs) and taps all along both delay lines
    "y2": ([(20, 7, 10, 4), (20, 7, 20, 7), (17, 18, 9, 9), (17, 18, 17, 18)], 80, 12),
    "y3": ([(17, 18, 4, 4), (17, 18, 6, 6), (17, 18, 9, 9), (17, 18, 13, 13)], 80, 12),  # one pair, graded fading
    # y2 and y3 returned corrupted captures (3,840 captured bits; see RESERVOIR_NOTES.md): the same in halves
    "y4": ([(17, 18, 4, 4), (17, 18, 9, 9)], 80, 12),
    "y5": ([(17, 18, 6, 6), (20, 7, 10, 4)], 80, 12),
    "y6": ([(17, 18, 13, 13), (17, 18, 17, 18)], 80, 12),  # more fading still
    "y7": ([(13, 9, 6, 4), (13, 9, 13, 9)], 80, 12),  # other delay pairs, half and all buffer pairs
    "y8": ([(8, 11, 4, 5), (20, 19, 10, 10)], 80, 12),
    "y9": ([(12, 13, 6, 6), (24, 25, 12, 12)], 80, 12),  # nearly equal delays, shorter and longer
    "y10": ([(36, 37, 18, 18), (48, 49, 24, 24)], 80, 12),  # longer delays still: more memory?
    "y11": ([(24, 25, 8, 8), (24, 25, 24, 25)], 80, 12),  # the best pair so far with less and with full fading
    "y12": ([(17, 18, 9, 9), (48, 49, 24, 24)], 80, 12),  # the best short and the best long reservoir together
}
SPREAD = {
    f"y{i}": (7, 4) for i in range(2, 20)
}  # variants whose captured points are spread evenly: (on line 1, on line 2)
TAP_CELLS = (3, 6, 9)  # captured points of line 1: the output of its 3rd, 6th, 9th lookup table


def word_bits(variant: str) -> int:
    """How many input bits a go frame carries and plays."""
    return WORD_BITS_OF.get(variant, 5)


def frame_bits(variant: str) -> int:
    """Bits of a command frame after its start bit: clear, go, read, the word."""
    return 3 + word_bits(variant)


def kinds(n: int, nbuf: int) -> list[str]:
    """Which of a line's ``n`` delay elements are buffer pairs ("b") — spread evenly — and which inverter pairs."""
    marks = {round((j + 0.5) * n / nbuf - 0.5) for j in range(nbuf)} if nbuf else set()
    return ["b" if i in marks else "i" for i in range(n)]


def cells(variant: str) -> dict:
    """{cell name: (logic cell, truth table, input signals, output signal)} of every fixed lookup table."""
    c = {}
    for r, (n1, n2, b1, b2) in enumerate(VARIANTS[variant][0]):
        col = COLUMNS[r]
        c[f"x{r}"] = (f"X{col}/Y{Y0 - 1}/lc0", 0x0096, ["uin", f"a{r}[{2 * n1 - 1}]", f"b{r}[{2 * n2 - 1}]", "clear"],
                      f"xo{r}")  # fmt: skip
        for line, n, nb, cx in (("a", n1, b1, col), ("b", n2, b2, col + 1)):
            k = kinds(n, nb)
            for i in range(2 * n):
                src = f"xo{r}" if i == 0 else f"{line}{r}[{i - 1}]"
                init = 0xAAAA if k[i // 2] == "b" else 0x5555  # buffer / inverter
                c[f"{line}{r}_{i}"] = (f"X{cx}/Y{Y0 + i // 8}/lc{i % 8}", init, [src], f"{line}{r}[{i}]")
    return c


def links(variant: str) -> list[tuple]:
    """(source cell, reading cell, input port) of the connections that close both feedback loops of every node."""
    out = []
    for r, (n1, n2, _, _) in enumerate(VARIANTS[variant][0]):
        out += [(f"a{r}_{2 * n1 - 1}", f"x{r}", "I1"), (f"b{r}_{2 * n2 - 1}", f"x{r}", "I2")]
        for line, n in (("a", n1), ("b", n2)):
            out += [(f"x{r}" if i == 0 else f"{line}{r}_{i - 1}", f"{line}{r}_{i}", "I0") for i in range(2 * n)]
    return out


def signals(variant: str) -> list[tuple]:
    """The captured signals in capture order: (reservoir, name, Verilog expression). The expression undoes the
    inversion of a point that lies after an odd number of inverters."""
    res, _, k = VARIANTS[variant]
    out = []
    for r, (n1, n2, b1, b2) in enumerate(res):
        out.append((r, "x", f"xo{r}"))
        if variant in SPREAD:  # points spread evenly along both lines (the last one near each line's end)
            taps = [(line, round((j + 1) * 2 * n / cnt)) for line, n, cnt in zip("ab", (n1, n2), SPREAD[variant])
                    for j in range(cnt)]  # fmt: skip
        else:
            taps = [("a", cell) for cell in TAP_CELLS[: k - 1]]
        for line, cell in taps:
            kd = kinds(n1, b1) if line == "a" else kinds(n2, b2)
            inverted = sum(kd[i // 2] == "i" for i in range(cell)) % 2
            out.append((r, f"{line}{cell}", ("~" if inverted else "") + f"{line}{r}[{cell - 1}]"))
    return out


def labels(variant: str) -> list[str]:
    """One human-readable label per reservoir."""
    return [f"reservoir {r} ({c[0]}, {c[1]} el.; {c[2]}, {c[3]} buf.)" for r, c in enumerate(VARIANTS[variant][0])]


def samples(variant: str) -> int:
    """Captured samples per signal."""
    return VARIANTS[variant][1]


def verilog(variant: str) -> str:
    """The Verilog of one variant (module ``pulse_ring``, the name the build expects)."""
    res, s, _ = VARIANTS[variant]
    sig = signals(variant)
    n, fb, wb = len(sig), frame_bits(variant), word_bits(variant)
    cb = (s + 2).bit_length()
    L = [f"// XOR time-delay reservoirs after Haynes et al. 2015, variant {variant}. GENERATED by",
         "// pulse_decay/design4.py (see its docstring). Drives only pin 27.",
         "module pulse_ring (input clk, input din, output dout);",
         "    // the oscillator's output is taken through ordinary routing and a global buffer inside the fabric: its",
         "    // dedicated route would appear to the pin check as an input at an IO site",
         "    wire clk48, osc48;",
         "    (* ROUTE_THROUGH_FABRIC = 1 *)",
         '    SB_HFOSC #(.CLKHF_DIV("0b00")) osc (.CLKHFPU(1\'b1), .CLKHFEN(1\'b1), .CLKHF(osc48));',
         "    SB_GB gb48 (.USER_SIGNAL_TO_GLOBAL_BUFFER(osc48), .GLOBAL_BUFFER_OUTPUT(clk48));",
         "    // ---- the stream interface, synchronised into the 48 MHz clock: one tick per stream cycle",
         "    //      (pin 35 is used only as a clock, of one toggling register; the toggles are what is synchronised)",
         "    reg t35 = 0;",
         "    always @(posedge clk) t35 <= ~t35;",
         "    reg [2:0] cs = 0;",
         "    reg [1:0] ds = 0;",
         "    wire tick = cs[1] ^ cs[2];",
         "    // ---- command frame: start bit, then clear go read and the word (word bit 0 is played first)",
         f"    reg [{fb.bit_length() - 1}:0] cnt = 0;",
         f"    reg [{fb - 2}:0] sh = 0;",
         "    reg clear = 1, rd = 0, go = 0, busy = 0, uin = 0;",
         f"    reg [{wb - 1}:0] word = 0;",
         f"    reg [{cb - 1}:0] k = 0;",
         f"    reg [{n * s - 1}:0] m = 0;",
         f"    wire [{n - 1}:0] sig;",
         "    integer j;",
         "    always @(posedge clk48) begin",
         "        cs <= {cs[1:0], t35};",
         "        ds <= {ds[0], din};",
         "        go <= 0;",
         "        if (tick) begin",
         "            if (cnt == 0) begin",
         "                if (ds[1]) cnt <= 1;",
         "            end else begin",
         f"                sh <= {{sh[{fb - 3}:0], ds[1]}};",
         f"                if (cnt == {fb}) begin",
         f"                    clear <= sh[{fb - 2}];",
         f"                    go <= sh[{fb - 3}];",
         f"                    rd <= sh[{fb - 4}];",
         "                    word <= {ds[1], " + ", ".join(f"sh[{i}]" for i in range(wb - 1)) + "};",
         "                    cnt <= 0;",
         "                end else cnt <= cnt + 1;",
         "            end",
         "        end",
         "        // ---- play the word and capture: S samples of every signal, the newest at index 0",
         "        if (go) begin",
         "            busy <= 1;",
         "            k <= 0;",
         "        end",
         "        if (busy) begin",
         "            uin <= word[0];",
         "            word <= word >> 1;",
         f"            for (j = 0; j < {n}; j = j + 1) m[j*{s} +: {s}] <= {{m[j*{s} +: {s - 1}], sig[j]}};",
         "            k <= k + 1;",
         f"            if (k == {s - 1}) busy <= 0;",
         "        end else if (rd & tick) m <= m << 1;",
         "    end",
         f"    assign dout = m[{n * s - 1}];",
         ""]  # fmt: skip
    for r, (n1, n2, _, _) in enumerate(res):
        L += [f"    wire xo{r};", f"    wire [{2 * n1 - 1}:0] a{r};", f"    wire [{2 * n2 - 1}:0] b{r};"]
    L.append("    // ---- the reservoirs: every lookup table fixed to its logic cell")
    for name, (bel, init, ins, out) in cells(variant).items():
        L.append(lut(name, bel, init, list(ins), out))
    L.append("    // ---- the captured signals, each first taken into a register of the 48 MHz clock")
    L.append(f"    reg [{n - 1}:0] sr = 0;")
    L.append("    always @(posedge clk48) sr <= {" + ", ".join(e for _, _, e in reversed(sig)) + "};")
    L += ["    assign sig = sr;", "endmodule", ""]
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.write(verilog(sys.argv[1]))
