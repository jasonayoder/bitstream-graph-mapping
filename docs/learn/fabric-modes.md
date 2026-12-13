# Fabric modes: how a genome becomes a circuit

**In one sentence.** A *fabric mode* is a fixed arrangement of simple logic nodes on the FPGA's grid of tiles, plus a
rule for reading a genome — a string of bits — as the settings of those nodes.

## The idea
An FPGA is a grid of **logic tiles**; each tile contains 8 **logic cells**, and each logic cell is a tiny programmable
truth table (a *LUT*, look-up table, with 4 inputs) with an optional **flip-flop** (a 1-bit memory that changes only
when the clock ticks). Wires and switches connect them. Writing random bits into all of that would mostly produce
garbage — or worse, two outputs driving the same wire.

So bgm fixes the *structure* in advance and lets evolution change only what is safe: which neighbours each node
listens to, which logic function it computes, and whether its output is stored in the flip-flop. That fixed structure
is the **mode**. Every mode uses the same small vocabulary:

- **node** — one logic cell used as a building block;
- **inputs** — which neighbours (north, south, east, west; in some modes also the node's own output or a constant 0)
  feed the node;
- **function** — the node's truth table: its output for every combination of input values;
- **register** — whether the output passes the flip-flop (changes only at clock edges) or goes straight through.

## The five modes
![Five small panels, each showing a 4×4 corner of one mode drawn at the real chip tiles: twoin and onein put one node in logic cell 0 of every tile; zigzag shifts every third row one tile to the left; alt4 alternates between logic cells 0 and 1 from column to column; thompson puts a cell of five logic cells (one function unit and four output multiplexers) in every tile](figures/modes_layouts.png)

*Each panel shows a corner of the layout at the chip's real tiles; the numbers are the logic cell (0–7) inside the tile
that holds the node (drawn from bgm's own `mode.tile()` / `lc_of()`).*

| Mode | Each node … | Genome bits per node | Good for |
|---|---|---|---|
| `twoin` | picks **2 inputs** from N/S/E/W (optionally own output, 0), any 2-input function, register or not | 9 or 11 | the standard: rich enough for sequence detectors and oscillators, small genomes |
| `onein` | picks **1 input**, a 1-input function (copy, invert, constant 0 or 1), register or not | 5–6 | the simplest fabric: chains and loops |
| `zigzag` | reads **all 4 neighbours**, any 4-input function (16-bit truth table) | 17 | dense: every tile used; rows offset so each node still has 4 neighbours |
| `alt4` | like zigzag, but on every other logic cell (alternating with the column) | 17 | 4-input nodes without the zigzag geometry |
| `thompson` | a whole **cell** of 5 logic cells: a function unit and 4 output multiplexers, as in the Xilinx XC6200 chip of Thompson's 1996 experiment | 19 per cell | recreating Thompson's setup |

## A worked example: one `twoin` node
![Block diagram of one twoin node: each of the two inputs A and B chooses one of N, S, E, W, own, 0 (3 genome bits each); a 4-bit truth table computes the output from A and B; one bit decides whether the output passes a flip-flop. Below, the 11 genome bits of the node: 3 for A, 3 for B, 4 for the truth table, 1 for the register](figures/twoin_node.png)

Suppose a node's 11 genome bits are `000 010 0110 1` (read left to right):

| Bits | Field | Meaning (input codes: 0 = N, 1 = S, 2 = E, 3 = W, 4 = own, 5–7 = constant 0) |
|---|---|---|
| `000` | input A | code 0: the **north** neighbour |
| `010` | input B | code 2: the **east** neighbour |
| `0110` | truth table f | f[a + 2b], bits in order f[0], f[1], f[2], f[3] = 0, 1, 1, 0 → output 1 when exactly one input is 1: **XOR** |
| `1` | register | on: the output is stored in the flip-flop and changes only at clock edges |

So this node computes "north XOR east", one clock cycle late. 64 such nodes (an 8×8 grid) plus an 8-bit **pin gene**
that chooses which node drives the output pin make the standard 712-bit genome.

## Words you will meet
- **Clamped input**: the node at the input corner simply copies the external input (its genome bits are ignored), so
  the input always enters the fabric.
- **Pin gene** and **Gray code**: the output node is chosen by 8 genome bits read as two Gray-coded numbers (row,
  column). In Gray code neighbouring values differ in one bit, so one mutation moves the output to a nearby node.
- **Clocked vs clockless**: with `clocked: false` the registers are switched off and the FPGA gets no clock at all —
  circuits then run free, which is how evolution finds oscillators (`no_input: true` also removes the input).
- **Template**: the parts of a mode that never change (the wires to the pins, long wires across the chip's RAM
  columns, the wiring table for every input choice) are computed once and cached; compiling a genome then only flips a
  few hundred bits.

## Where it appears in bgm
- In a config: the `mode:` block, e.g. `name: twoin`, `params: {preset: fabric8, inputs: news_own_zero, output:
  pin_gene}` — every option in [configs/README.md](../../configs/README.md#mode).
- In the code: [`src/bgm/modes/`](../../src/bgm/modes/README.md) (`twoin.py`, `lutgrid.py`, `thompson.py`); the
  genome → circuit step is `decode`, the genome → bits step is `compile`.
- This page's figures are drawn by `docs/learn/figures/make_figures.py` from that code.

## Further reading
- Journal entries [13 — grid modes](../history/13_GRID_MODES.md) and
  [15 — two-input nodes, full fabric](../history/15_TWO_INPUT_FULL_FABRIC.md) (how the modes were designed and
  checked), [01 — iCE40 bitstream and tiles](../history/01_ICE40_BITSTREAM_AND_TILES.md) (the chip underneath).
- A. Thompson (1996), *An evolved circuit, intrinsic in silicon, entwined with physics*, Proc. ICES 1996, LNCS 1259,
  Springer — the experiment the `thompson` mode recreates.
