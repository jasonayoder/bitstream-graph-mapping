# Grid modes for evolution (fixed-neighbourhood genomes)

**Status (2026-11-29): desired goals recorded; regions/torus/span study done offline (`grid_study.py`,
section "Regions, torus and RAM-gap spans"); no template or compiler support built yet.**
All routability claims below were checked offline against the compiler's chip tables
(`graph_asc.TRACK_SRC`, `graph_asc.LCIN`) with a small backtracking solver; none has been through
compile → decompile → simulate yet. Figures: `figures/skewed_grid/` (scripts alongside).

## Idea
Instead of free graphs, every node is a logic cell (LC) in a regular grid and reads only from its
grid neighbours. Routing comes from a fixed template; the genome is mostly LUT (+ DFF) bits, and
a LUT bit has the same meaning in every node wherever pins are fixed.

## The routing fact that shapes everything
A neighbour's LC i output enters a tile only on the 4 tracks `local_g0_i … local_g3_i`, and each
direction reaches only 2 of them:

| From | Tracks for neighbour LC i |
|---|---|
| top, bot, lft, bnr | `local_g0_i`, `local_g1_i` |
| rgt, tnl, tnr, bnl | `local_g2_i`, `local_g3_i` |
| own tile | any of the 4 |

Pin reach: for LC i reading index-i tracks, in_0/in_2 see g0_i, g2_i and in_1/in_3 see g1_i, g3_i
(the parity pattern flips for odd LCs, which cancels out; in_3 misses g0_1 on even LCs and g0_0 on
odd LCs). Consequence: a plain square NEWS grid with all nodes at the same LC index cannot give a
node all 4 inputs (top, bot and lft compete for 2 tracks). Figure: `square_grid_problem.png`.

## Desired modes (user, 2026-11-29)
| # | Mode | Inputs per node | Layout | Density | Pins |
|---|---|---|---|---|---|
| 0 | single input (for completeness / exercise) | 1 of N,E,S,W, chosen per node | square | 8 layers (100 %) | fixed per direction possible (e.g. N→in_0, S→in_1, E→in_2, W→in_3) |
| 1 | **two-input, per-node choice** | 2 of N,E,S,W, chosen per node | square | 8 layers (100 %) | depend on the chosen pair (see below) |
| 2 | **four-input, alternating columns** (option 1) | N,E,S,W | square | up to 50 % (4 grids) | fixed: N→in_0, S→in_1, W→in_2, E→in_3 |
| 3 | four-input, skewed grid (**superseded by 4, 2026-11-29**; kept for reference) | N,E,S,W | skewed | up to 100 % (8 grids) | fixed: N→in_0, S→in_1, E→in_2, W→in_3 |
| 4 | **four-input, zigzag** (user chose it over skewed, 2026-11-29) | N,E,S,W | rectangular zigzag | 100 % (8 grids) | fixed: N→in_0, E→in_1, S→in_2, W→in_3 |
| 5 | **Thompson cell** (user, 2026-11-29) | function unit reads N,E,S,W; 4 directional outputs with pass-through | square | 1 cell per tile (5 of 8 LCs) | fixed (see below) |

### Mode 0: single input
- Node function: 2 bits over one input (0, 1, buffer, inverter) + optional DFF; direction choice
  (2 bits) is part of the genome.
- In-degree 1 means a functional graph: each connected component holds **at most one loop**
  (exactly one unless it contains a constant node). Useful as a simple exercise / baseline.
- Routing is trivial (one source per LC index); all 24 direction→pin maps work on every LC.

### Mode 1: two inputs, per-node choice
- **Implemented for the full fabric 2026-11-30, verified offline: docs/15.**
- Any of the 6 pairs routes, at all 8 layers per tile; 300 random tiles with a random pair per
  node all routed. Reason: only the node at LC i uses index-i tracks, and a pair never needs more
  than the 2 group-0/1 tracks.
- **No fixed direction→pin map works for all 6 pairs** (with N0 S1 E2 W3, the pair S+W fails).
  So the genome stores the function as 4 bits over logical inputs (A, B), and the compiler places
  A/B on pins that fit and expands to the 16-bit LUT. Genome meaning is consistent; the physical
  bits shift when the pair changes.
- Allows loops (clockless / Thompson regime) and keeps full density.

### Mode 2: four inputs, alternating LC by column (option 1)
- Even columns hold the node at LC i, odd columns at LC i+1 (pairs 0/1, 2/3, 4/5, 6/7 → 4 grids).
  W and E then arrive on the other index's tracks, so N/S keep g0/g1 of their own index.
- Example, node in an even column at LC0: N top LC0 → g0_0 → in_0; S bot LC0 → g1_0 → in_1;
  W lft LC1 → g1_1 → in_2; E rgt LC1 → g2_1 → in_3.
- 4 nodes per tile; the 4 other LCs are free (I/O, extra nodes), 16 of 32 tracks used.
- Verified for all 4 grids in one tile at once. Figure: `option1_alternating_lc.png`.

### Mode 3: four inputs, skewed grid
- N = top (0,+1), S = bot (0,−1), E = tnr (+1,+1), W = bnl (−1,−1). Topologically a square grid;
  on the chip the E–W rows run diagonally. Logical (u, v) ↔ tile (x, y) = (u, v + u).
- Each LC i uses exactly g0_i…g3_i, so all 8 layers fit at once: 32 tracks, 32 pins.
- A rectangular logical grid is a parallelogram on the chip (e.g. 8×8 logical needs 8 tile
  columns × 15 rows of bounding box). The diagonal hop may differ slightly in delay from N/S.
- The 8 layers are independent (no tracks left for links between layers).
- Figures: `skewed_grid_1_physical.png`, `skewed_grid_2_logical.png`, `square_grid_problem.png`.

### Mode 5: Thompson cell (pass-through routing, like the XC6216)
Thompson's cells have **four outputs, one per direction**, each driven by the function unit F or by the
signal arriving at one of the other three faces (so a cell can route through while computing). An
iCE40 LC has one output, so one Thompson cell = **5 LCs in one tile**:
- F (function unit): LUT over the 4 arriving signals N, S, E, W.
- N-out, S-out, E-out, W-out: one LUT each over F + the 3 other arriving signals (never the side it
  drives). Thompson-style the LUT is a selector (F/N/S/E/W, optionally inverted, ~2–3 genome bits);
  extended mode evolves all 16 bits.
- A tile's N input is the north neighbour's S-out, etc. The four arriving signals come from four
  different LC indices, so a plain **square** NEWS grid routes (no 3-on-2-tracks conflict).
- Pins fixed: F reads N→in_0, S→in_1, E→in_2, W→in_3; output LC X uses the same pins with F on X's pin.
- Routability: all 6,720 role assignments (which 5 LCs) route locally with free pins; fixed pins too.
- Capacity: one cell per tile → center 12 × 30, full fabric 22 × 30; Thompson's 10 × 10 fits easily;
  3 LCs per tile stay free.
- Edges: dead-end (constant inputs, as in Thompson's IOBs) or torus. **Folding is impossible here**
  (4 copies × 5 LCs > 8), so the torus wraps on **flat span paths** (horizontal and vertical spans,
  routed by PathFinder together with the RAM-gap crossings). The router is sensitive to the role
  assignment, so the template tries a short list of role sets (`TH_ROLE_SETS`) and keeps the first
  that routes; the genome meaning does not change.
- Differences from Thompson: pass-through goes through a LUT (his: a mux), and wrap/gap links are
  slower spans; clockless timing will not be identical. Figure: `figures/thompson_cell/thompson_cell.png`.
- **Implemented 2026-11-29 for stage 7** (10 × 10, dead-end, top-right of center): `tone/thompson.py`,
  offline checks pass, hardware controls pass; see docs/14.
- Results (`python3 grid_study.py thompson`, chip tables + PathFinder, all OK): dead-end 10 × 10,
  12 × 30 (center), 22 × 30 (full, 120 gap signals); flat torus 10 × 10, 12 × 30, 22 × 30 (224 span
  signals), 7 × 9 and 20 × 24 at offsets across a gap; torus sweeps 10 × H for H = 3–30 and W × 10 for
  W = 3–12 in the center all route (some sizes need the 2nd/3rd role set). Not yet compiled/simulated.

## Alternatives considered (not chosen)
- Relay W through a second LC (option 2): 4 grids, all 8 LCs busy (4 nodes + 4 relays), W one LUT
  slower. Pins N→in_0, S→in_1, W→in_2, E→in_3, relay input in_1. `option2_relay_lc.png`.
- W on a span wire (option 3): 4 grids (layers 0/2/4/6) with 4-tile spans; 8 layers did not fit;
  12-tile spans not tried. Extra bits, shared wires, breaks at RAM columns. `option3_span_wire.png`.

## Regions, torus and RAM-gap spans (study 2026-11-29, `grid_study.py`)
Checked against the chip tables (tracks, pins, span nets, span switches); not yet compiled/simulated.
Run: `python3 grid_study.py` (torus basics), `python3 grid_study.py route` (gap rows),
`python3 grid_study.py matrix` (everything below, ~5 min).

### Regions
Logic is three islands, each 30 rows (y 1–30): x 1–5, **x 7–18 (center, 12 columns)**, x 20–24;
RAM columns at x 6 and 19. Region modes: `center` (12 × 30 tiles) and `full` (22 × 30 tiles). Any
M × N sub-grid can sit anywhere inside either (checked at several offsets).

### Torus by folding (local routing only, no spans)
A ring of length L is laid out going out on one LC layer and back on a partner layer, so every logical
neighbour is either an adjacent tile on the same layer or the **same tile, partner layer** (own-tile
track). Folding both axes: a W × H torus occupies about W/2 × H/2 tiles × 4 layers (same LC count as
an unfolded W × H grid). Partner layers must have the same LC parity: tori on LCs {0,2,4,6} and {1,3,5,7}.
- Pins: fixed, but on the folded-back layers they follow the **physical** direction (a fixed swap of
  the E/W and/or N/S LUT inputs, done by the compiler). Fixed *logical* pins collide at the fold tiles.
- Plain (unfolded) torus would need 84 long wrap edges for 12 × 30 (spans); folding avoids all of them.
- Odd sizes: skew, mode 2 and 1-input route at odd W and H; **2-input routes at odd W but odd H fails
  for some pair choices** (the turn-around row adds a third demand on a 2-track group). Use even H.

### Crossing the RAM columns on spans (full fabric)
Grid rows stay horizontal across the gap (skew uses a per-region row offset), so a crossing is
(5,y)↔(7,y) or (18,y)↔(20,y), on the same row. Findings:
- **One span hop is not enough**: an LC drives only ~3 horizontal span wires, and each lands on a few
  specific tracks, mostly already used (skew at 100 %: none fit except LC0; even mode 2 fails).
- **Multi-hop with span-to-span switches works** for every mode at full density, on all 30 rows,
  both gaps, both directions: a congestion-negotiating router (PathFinder) restricted to horizontal
  sp4_h/sp12_h wires in the row (so rows never interact) finds disjoint paths with 2–4 switch steps
  (driver + 0–2 span switches + local track mux). These paths are fixed template bits, identical in
  every candidate.
- Caveats: span paths are slower than local hops (W/E across a gap differs in delay, clockless);
  the IO template's spans (tone in, pin 27 out, clock) must be routed around them; the compiler's
  "no spans" check becomes "only template spans".

### New 4-input option: zigzag grid (rectangular, 100 %)
A search for drift-free layouts found a **period-3 zigzag**: rows horizontal (E = rgt, W = lft), and
the vertical step cycles by row type (y mod 3): top, tnl, tnr. Every node gets 2 inputs from groups
0/1 and 2 from groups 2/3, so all 8 layers fit. Footprint is a rectangle one column wider than M
(row type 2 is shifted left by one), so per island one column is lost: center 11 × 30, full fabric
19 × 30 logical (8 layers). Fixed pins, e.g. N→in_0, S→in_2, E→in_1, W→in_3. Folded torus works.
Compared with the skewed grid (parallelogram: M columns need N + M − 1 rows, so center max 12 × 19),
the zigzag fits much larger rectangles.

### Verified matrix (all OK)
Read the counts as **capacity, not one grid**: "8 layers" = 8 independent grids (one per LC layer;
layers never connect), "2 tori" = 2 independent tori (each folded torus uses 4 layers). A single
M × N torus is one logical grid with wrap-around only at its outer edges; folding is purely its
physical placement (M/2 × N/2 tiles × 4 layers). The sizes are the largest that fit the region.
| Mode | center dead-end | center folded torus | full dead-end | full folded torus |
|---|---|---|---|---|
| 1-input (8 layers) | 12 × 30 | 24 × 60 (2 tori) | 22 × 30 | 44 × 60 (2 tori) |
| 2-input (8 layers) | 12 × 30 | 24 × 60 (2 tori) | 22 × 30 | 44 × 60 (2 tori) |
| 4-input alternating (4 grids) | 12 × 30 | 24 × 60 (1 torus) | 22 × 30 | 44 × 60 (1 torus) |
| 4-input zigzag (8 layers) | 11 × 30 | 22 × 60 (2 tori) | 19 × 30 | 38 × 60 (2 tori) |
| 4-input skewed (8 layers) | 12 × 19 | 24 × 38 (2 tori) | (parallelogram; not run) | — |

Plus sub-grids at offsets (7 × 5, odd 9 × 13 / 15 × 21 / 13 × 7 tori, a 10 × 8 torus across a gap).

### Dead-end edges
Leave the missing neighbour's pin unconnected and let the compiler fold the LUT so the node reads a
fixed constant (0 or 1) there: take the half of the truth table where that input is the constant and
copy it over the other half. This does not depend on what an unconnected pin reads in silicon.

## Still to decide (user)
- Region (center / full) and M × N per experiment; number of layers used.
- Edge mode per experiment: dead-end (constant 0 or 1?) or folded torus.
- ~~Zigzag vs skewed~~: **zigzag** (2026-11-29).
- Dead-end constant: per-side setting (0/1). Thompson's paper does not state it; the XC6200 data sheet's reset
  state implies **constant 0** if he left unused IOBs/cells at defaults (inference; `references/xc6200/NOTES.md`).
  Suggested Thompson-like default: 0 on all sides.
- Where the tone input (pin 26, via span) enters and which node drives pin 27.
- Clock on/off per experiment (loops are possible in modes 0, 1, 3 and 2).
- The evolutionary algorithm itself (stage 7).

## Next technical steps (when the user says go; offline)
1. Template generator per mode (fixed tracks/pins), producing graphs the existing compiler accepts,
   or bits directly.
2. Compile → decompile → simulate checks for each mode, at full chosen density.
3. Combinational-loop support in the checks (currently DAG-only) before clockless runs.
