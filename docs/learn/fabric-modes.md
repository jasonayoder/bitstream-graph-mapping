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

*How to read it:* each panel is a 4×4 corner of the layout, drawn at the chip's real tiles (grey squares; x to the
right, y up), from bgm's own `mode.tile()` / `lc_of()`. A dot is a node; its number is the **logic cell** (0–7) inside
the tile that holds it. **Blue = logic cell 0, orange = logic cell 1** — only `alt4` uses two different logic cells,
alternating from column to column. Grey lines show which neighbours a node can read. In the `thompson` panel, a cell
is five logic cells in one tile: **blue = the function unit**, **green = its four output multiplexers** (one per
side).

| Mode | Each node … | Genome bits per node | Good for |
|---|---|---|---|
| `twoin` | picks **2 inputs** from N/S/E/W (optionally own output, 0), any 2-input function, register or not | 9 or 11 | the standard: rich enough for sequence detectors and oscillators, small genomes |
| `onein` | picks **1 input**, a 1-input function (copy, invert, constant 0 or 1), register or not | 5–6 | the simplest fabric: chains and loops |
| `zigzag` | reads **all 4 neighbours**, any 4-input function (16-bit truth table) | 17 | dense: every tile used; rows offset so each node still has 4 neighbours |
| `alt4` | like zigzag, but on every other logic cell (alternating with the column) | 17 | 4-input nodes without the zigzag geometry |
| `thompson` | a whole **cell** of 5 logic cells: a function unit and 4 output multiplexers, as in the Xilinx XC6200 chip of Thompson's 1996 experiment (details below) | 19 per cell | recreating Thompson's setup |

## Example circuits: what the arrows look like
![Two 4×4 example circuits from random genomes. Left, onein: every node has one arrow from the neighbour it reads (or reads a constant 0 where its chosen side faces off the grid) and a function: copy, invert, 0 or 1. Right, twoin: every node has two arrows, A and B, from the neighbours it reads, and a 2-input function such as AND, OR, XOR, NAND; thick borders mark registered nodes; one node drives the output pin](figures/mode_examples.png)

*Read it like this:* each box is a node, its text is the node's function, and a **thick border** means its output is
registered (it changes only at clock edges). In `onein` (left) every node has exactly **one** incoming arrow — the
neighbour its genome chose; a small `0` means the chosen side faces off the grid and reads a constant 0. In `twoin`
(right) every node has **two** inputs, A and B, so two arrows (both can come from the same neighbour). Both are random
genomes decoded by bgm, which is what evolution starts from: most connections lead nowhere useful, and evolution's
job is to find the few arrangements that do the task. One node (chosen by the pin gene) drives the output pin.

## Why the zigzag? (4-input nodes)
A 4-input node needs signals from all four neighbours at once — and here the chip's wiring gets in the way. A
neighbour's output can enter a tile only on **2 of its local tracks**, and *which* 2 depends on the direction it comes
from (blue tracks: from the top, bottom, left or bottom-right; orange tracks: from the right, top-left, top-right or
bottom-left).

![Three panels with a node and its four neighbours. In a square grid, the neighbours above, below and to the left all need the 2 blue tracks, so it does not fit. In the zigzag, the north neighbour sits top-left or top-right depending on the row, so each node needs exactly 2 blue and 2 orange tracks: it fits](figures/zigzag_why.png)

- **Square grid:** north (top), south (bottom) and west (left) all arrive on the same 2 blue tracks — three signals for
  two tracks. A node cannot get all four inputs (it works for 1- and 2-input nodes, which is why `onein` and `twoin`
  use a square grid).
- **Zigzag:** every third row is shifted one tile to the left, so a node's "north" neighbour sits top-left or
  top-right in some rows (and its "south" neighbour bottom-left or bottom-right). Each node then needs exactly 2 blue
  and 2 orange tracks, so all four inputs fit — at **full density** (every logic cell of every tile can hold a node).
- **`alt4`** solves the same problem differently: neighbouring columns use different logic cells (0 and 1), whose
  outputs arrive on different tracks. It keeps a square grid but can use only half the logic cells (50 % density).

(The tracks and the search that found the zigzag: journal [13 — grid modes](../history/13_GRID_MODES.md).)

## How many nodes fit on the chip
The chip has **660 logic tiles** (22 columns × 30 rows, in three islands between two RAM columns), each with 8 logic
cells. A *layer* is one complete grid; several layers can share the same tiles on different logic cells, but layers
never connect to each other.

![Left: one logic tile with its 8 logic cells side by side, cells 0, 1 and 2 coloured blue, orange and green. Right: three 4×4 grids drawn pulled apart one above the other — layer 0 uses logic cell 0 of every tile, layer 1 logic cell 1, layer 2 logic cell 2; a dashed line through the same tile in all three shows they share tiles but never connect](figures/layers.png)

*A layer is not a physical level.* The chip is flat: every tile holds its 8 logic cells side by side (left). Layer
*k* is the grid made of logic cell *k* of every tile, so the figure pulls the layers apart vertically only to show
that they share the same tiles while staying separate circuits. Several layers mean several independent circuits
evaluated at the same time on one chip; they would need their own inputs and outputs, which is what the
[pin map](../reference/pin-map.md) work is for.

| Mode | Logic cells per node | Largest grid, one layer | Layers that fit together | Most nodes on the chip | What bgm builds today |
|---|---|---|---|---|---|
| `twoin` | 1 | 22 × 30 = 660 (full chip, crossing the RAM columns) | 8 | 5,280 | one layer, up to the full 22 × 30 (standard: 8 × 8) |
| `onein` | 1 | 22 × 30 = 660 | 8 | 5,280 | one layer inside one island, up to 12 × 30 = 360 |
| `zigzag` | 1 | 19 × 30 = 570 (one column lost per island) | 8 | 4,560 | one layer inside one island, up to 11 × 30 = 330 |
| `alt4` | 1 (two alternating) | 22 × 30 = 660 | 4 | 2,640 | one grid inside one island, up to 12 × 30 = 360 |
| `thompson` | 5 per cell | 22 × 30 = 660 cells (one per tile; 3 logic cells stay free) | 1 | 660 cells (3,300 logic cells) | one block inside one island, up to 12 × 30 = 360 cells (standard and verified: 10 × 10) |

"Largest grid" and "layers" are what journal 13's routing study showed to fit; bgm implements one layer per mode, and
only `twoin` crosses the RAM columns so far.

## The `thompson` mode: what is different
The `thompson` mode recreates the cell of the Xilinx XC6200 that Thompson evolved on in 1996, so it differs from the
other modes in several ways:

| | `twoin` (for comparison) | `thompson` |
|---|---|---|
| One grid position is … | a node = 1 logic cell | a **cell = 5 logic cells** in one tile: a function unit F and four output multiplexers (N, S, E, W) |
| Density | 1 of the tile's 8 logic cells; up to 8 layers | 5 of 8 logic cells; only 1 layer fits |
| Outputs | one output, read by any neighbour that chooses it | **four outputs, one per side**; each sends either F or a signal arriving from another side — so a cell can **pass a signal through** while computing something else |
| Inputs | chooses 2 of N/S/E/W (+ own, 0) | F reads 3 of the 4 arriving signals (chosen by genome bits x1–x3); every side's arriving signal is fixed wiring |
| Function | any 2-input truth table (4 bits) | XC6200-style: F = Y2 if X1 else Y3, with each Y = X, NOT X, 0 or 1 |
| Register | per node | only on F |
| Genome | 9–11 bits per node | 19 bits per cell (10 × 10 cells = 1,900 bits) |
| Routing | per input choice, from a template table | **entirely fixed** in the template; a genome changes only truth-table and register bits |

Differences from Thompson's chip: the pass-through goes through a look-up table (his used a multiplexer), and the
timing of an iCE40 differs from an XC6200, so clockless behaviour will not be identical.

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
  column). In Gray code neighbouring values differ in one bit, so the neighbouring node is always one mutation
  away (other mutations can still jump further). Details: [encoding ideas](encoding.md).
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
