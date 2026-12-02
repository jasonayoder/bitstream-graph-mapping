# bitstream-mapping-claude

The question: on an iCE40UP5K, if you write the same 1s and 0s into every tile,
do all tiles get the same logic and the same local connectivity?

Run it with `./run.sh` (about 1 minute). It needs yosys, arachne-pnr and Project
IceStorm (`icepack`, `icebox_*`, and `icebox.py` in `/usr/local/bin`). Full
numbers are in `REPORT.md`, which every run regenerates.

| file | purpose |
|---|---|
| `design/seed.v` | 5-bit counter. arachne-pnr fits all of it in one logic tile, (5,30). |
| `design/spill.v` | 8-bit counter. Its main tile reads a neighbour tile and drives a span-4 wire. |
| `design/pins.pcf` | clk on pin 35 (global buffer), q on pin 39 (SG48 package) |
| `experiment.py` | all the experiments (E0-E4) |
| `build/` | generated `.asc`, `.bin`, Verilog, VCD files |

## Findings

**Yes, for logic tiles, at the level of tile bits (`.asc`):**
- I copied the seed tile's 864 bits into all 660 logic tiles. Every tile decodes to the
  same LUTs, flip-flops, carry chain and local routing as the seed.
- `icebox_vlog` turns the result into 660 counters with 5 flip-flops each.
- In a yosys simulation all 660 go through exactly the same state sequence.
- No wire is driven by more than one source.

The connectivity is **relative**. The bits say things like "my left neighbour's output 3"
or "the span-4 wire at local index 46". So the same bits give the same local wiring, but
connected to different physical wires and neighbours:
- **Span wires:** `sp4_h_r_46` is a different physical wire in each copy, because the wire
  indices shift by one position per tile.
- **Neighbour inputs:** `neigh_op_bot_*` reads the tile below. If the tile below is also a
  copy, the copies chain together into one larger circuit instead of staying independent.

**Things that break "same bits = same circuit":**
1. **Column buffers for the global clock.** A few logic tiles also hold column-buffer
   enable bits for the global networks. Overwriting all logic tiles cleared them
   (`icebox_colbuf -c` reports 132 tiles with missing drivers). On real hardware the clock
   would not reach those parts of each column; `icebox_colbuf -f` repairs it.
2. **Non-logic tiles.** In RAM, DSP, IPCON and IO tiles the same bit positions mean
   different things. The pattern turns into RAM address, data and mask connections,
   output drivers, IO pin-type and PLL settings, or bits with no known function.
3. **Contention.** In a sweep over an 8x8 block:
   - None of the 96 "LC output to span wire" drivers, replicated alone, ever shorted.
     Each copy's wire is a different physical wire.
   - Adding a span-to-span routing switch can join one copy's driven wire to its
     neighbour's. In 2 of the 360 cases (both orientations of the same switch,
     `sp4_h_l_37 <-> sp4_h_r_0`), two LC outputs end up driving one net.
4. **The raw `.bin` is not organized by tile.** The file is always 104086 bytes. One tile
   bit is one file bit, but:
   - a tile's 16 rows land in 16 different CRAM rows, 692 bits apart;
   - in the right-hand banks the columns are stored in reverse order.

   So copying a block of bytes in the `.bin` does not copy a tile. Work at the `.asc`
   level and let `icepack` lay out the bits.

## Caveats
- The installed nextpnr would not start (its Boost library is missing), so arachne-pnr
  did place and route.
- The contention check uses icebox's chip database. It treats `routing` entries as
  bidirectional switches and `buffer` entries as one-way drivers.
- Simulation used the netlist produced by `icebox_vlog`. Nothing was loaded onto a board.

## Logic-tile anatomy and local-only genome (`tile_anatomy.py`)
Run it after `experiment.py`; it takes about 4 minutes and writes `TILE_ANATOMY.md` and `build/anatomy.json`.
- Assigns each of the 864 logic-tile bits to one function. 807 bits have a known
  function; no bit belongs to two functions.
- Defines a local-only genome:
  - LUT and LC-config bits (160) are evolved as raw bits.
  - Each LC-input mux and local-track mux (32 of each) is a "pick one source" gene.
    Track genes only offer local sources.
  - Clock-select and column-buffer bits are copied from a template tile.
  - Span drivers, span-to-span switches and carry-in stay 0.
- Tested 60 random genomes per encoding:
  - Gene-encoded genomes never used span wires, never shorted (inside one tile or
    tiled 6x6), and decoded the same in any interior tile.
  - Raw-bit mutation fed about 65% of the used local tracks from span wires, and
    50 of 60 samples shorted through the LUT-cascade bit.
- `random_genome("thompson")` is a variant closer to Thompson's XC6216 setup
  (nearest-neighbour cells, no clock):
  - No clock: DFF, carry and set/reset bits stay 0 and no clock or global bits are
    written, so every LC is combinational (feedback loops allowed). Only the 128 LUT
    bits are raw.
  - 4 neighbours: track genes drop the diagonal neighbours (tnl, tnr, bnl, bnr).
    Groups 0-1 offer own LC, top, bot, lft; groups 2-3 offer own LC and rgt.
  - No LUT cascade or carry-in sources on the LC inputs.
  - 200 random Thompson-mode genomes broke none of these rules, and the 60-sample test
    above gave the same clean result as the local genome.

## Slides (`slides/`)
To build: `cd slides && python3 make_figures.py && NODE_PATH=$PWD/node_modules node build_deck.js`.
This produces `ice40_bit_evolution.pptx`, plus a PDF made with LibreOffice. pptxgenjs
is installed in `slides/node_modules`.

## Graph -> .asc compiler (`graph_asc.py`)
Compiles a graph of nodes into an `.asc` using only local resources, and decompiles it
back. Each node is a 4-input LUT with an optional flip-flop, and edges must connect
nodes in the same tile or in one of its 8 neighbouring tiles. `python3 graph_asc.py`
runs the self-test (about 1 minute) and writes `GRAPH_ASC.md`.
- **Pipeline:** placement (simulated annealing) -> per-tile routing (backtracking over
  track and LC-input choices, permuting the truth table to match the chosen input pins)
  -> bits.
- **Decompile:** uses the generic IceStorm database and wire tracing, so it is
  independent of the compiler's own tables.
- **Self-test on 10 random graphs (6-96 nodes):**
  - the graph decompiled from the packed and unpacked bitstream equals the compiled one;
  - `icepack` is deterministic;
  - every node output matches a reference Verilog model in yosys simulation.
- **Graph-level mutations each change bits in exactly one tile:**
  - new truth table: 8 bits;
  - toggle the flip-flop: 1 bit;
  - add a node: 25 bits;
  - rewire one edge: 5 bits (routing keeps existing track and pin choices);
  - remove a leaf node: 25 bits.

## Graph-to-bits deck (`slides2/`)
`graph_to_asc.pptx` and `.pdf` cover:
- the five bit subsets that implement a graph (LUT, register, LC input mux, local track
  mux, tile clock), with exact positions and value tables;
- a six-step build (one node -> self-edge -> second node -> neighbour-tile node ->
  function change -> edge removal), each step showing the graph next to the real
  `.asc` tile with changed bits highlighted.

To rebuild: `cd slides2 && python3 graph_story.py && NODE_PATH=$PWD/node_modules node build_deck2.js`.
`graph_story.py` checks every step (compile, pack, unpack, decompile, simulate) before
exporting it.

## Full-fabric test (`full_fabric_test.py`)
Puts one node in every LC of the UP5K: 5280 nodes in 660 tiles. A chain of edges runs
through every LC in each of the three logic islands, which are separated by the RAM
columns at x=6 and x=19. Dense random neighbour edges are added on top.

There are two variants. The default gives each node 1-4 inputs: 13,156 edges, about 3 min.
`DENSITY=max` gives every node 4 inputs: 21,120 edges, every LC input in the fabric used,
about 14 min. Results go to `FULL_FABRIC.md` and `FULL_FABRIC_MAX.md`.

Both variants pass all 8 checks:
- every LC is used exactly once;
- no set bit lies outside the graph subsets;
- no span wire or routing switch is on;
- no net in the fabric has two drivers;
- the column-buffer repair touches only ColBufCtrl bits;
- `icepack` is deterministic and the `.bin` round trip is identical;
- the decompiled graph equals the compiled graph;
- every node's output matches the reference model in yosys simulation.

### Why edges were rejected (`analyze_rejections.py`)
This replays the maximum-density edge generation and classifies each rejected candidate
edge. Over 120 tiles there were 3,190 candidates and 309 rejections:
- 308 were track capacity: the tile needed more distinct sources with the same LC index
  than there are tracks that can carry them;
- 1 was pin reach: tracks existed, but no LC input pin could see the right one;
- 0 were a router search limit.
A rejected edge was dropped, and the test generator tried a different source node instead.

## Fabric-structure deck (`slides3/`)
`fabric_structure.pptx` and `.pdf` explain how tiles, LCs, input pins, local tracks,
nodes and edges relate, and where each lives in the `.asc`. They also cover the router,
the track index and direction rules, pin reach, a neutral variant (same graph, 13
different bits), the cause of rejected edges, column buffers, and the full-fabric results.

To rebuild: `cd slides3 && python3 deck3_data.py && NODE_PATH=$PWD/node_modules node build_deck3.js`.

## Pulse-count hardware path (`pulse_test.py`, `pulse_run.py`)
`pulse_test.py` builds and verifies, offline, five graph bitstreams for iCEFARM's `pulsecount` firmware:
Johnson rings of 16, 240 and 480 nodes, an 8-bit LFSR, and the 16-node ring moved to another region.
Results go to `PULSE_OFFLINE.md` and `build/pulse/manifest.json`.

Each bitstream is:
- exactly 104,090 bytes (an empty `.comment` gives icepack's 4-byte comment block);
- clocked at 48 MHz from pin 35, with its output on pin 27 driven by LC0 of tile (18,30);
- free of span wires.

`pulse_run.py` (Python 3.12 venv `.venv312`, `icefarm==0.1.16`) reserves exactly one board through the
local iCEFARM server and compares the measured pulses per second with the predictions.

## Span routing (`span_route.py`)
The router searches the UP5K's span-wire network for a path from any LC output to an FPGA output pin.
It never uses nets the design already drives, and it rejects any route whose bits turn on switches it
didn't intend. Results go to `ROUTING.md`:
- every LC can reach all 10 RP2350-shared pins, in 2-10 switches;
- 4 pin-27 demos are ready for the current pulsecount firmware (`build/route/manifest_pin27.json`);
- a 10-pin discovery design is ready for the multi-channel firmware.

## Firmware (`firmware/`)
Option C draft (`pulse_count_v2`), built in a Docker image that reproduces iCEFARM's deployed
firmware byte for byte. Not deployed; see `firmware/README.md`.

## Batch 2 and the staged firmware trial
- `batch2.py` -> `BATCH2.md`: 21 more graphs, with predictions from an exact cycle model of the graph;
  63/63 evaluations on hardware.
- `FIRMWARE_TEST_PLAN.md`: incremental, remote-safe trial of the v2 firmware stages on one board
  (`firmware/route_a.py`, `build/fwtest/`, `patches/icefarm_pulsecount_v2/`).
