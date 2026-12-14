# Graph → .asc mapping (compiler, encodings, constraints)

Code: `graph_asc.py` (compiler, decompiler, self-test); `experiment_lib.py` (wire/contention helpers).

## Graph model
```python
node = {"lut": <16-bit truth table over its ordered inputs>,
        "dff": True/False,          # output registered on the global clock
        "inputs": [source node ids] # <= 4, distinct
}
# LUT bit k = f(in0=k&1, in1=k>>1&1, in2=k>>2&1, in3=k>>3&1); unused inputs must not affect f
# placement: node -> (tile x, tile y, lc 0..7)
```
Registers start at 0 after configuration. Combinational nodes must form a DAG (no combinational
loops) for now. The user wants loops allowed later (Thompson phase).

## The five bit subsets a graph uses (per logic tile, LC j)
| Graph element | Bits | Value meaning |
|---|---|---|
| node function | 16 LUT bits, rows 2j/2j+1, cols 36–43 | truth table (re-indexed for the physical pins used) |
| node register | B(2j)[45] | 1 = DFF, 0 = combinational |
| edge, destination end | `lutff_j/in_k`: 5 bits in cols 26–35 | 1 enable + 4 select: one of 16 local tracks |
| edge, middle | `local_gG_i`: 5 bits in cols 14–25 | 1 enable + 4 select: own LC i or a neighbour's LC i |
| tile clock (once per tile) | B2[0–2] B3[0,2] | 01100 = glb_netwk_4 |

Everything else stays 0 (span drivers, span switches, carry-in), except ColBufCtrl from the template.
A node = 17 bits. An edge = 10 bits in the destination tile, or 5 if its source is already on a track.

## Mux encodings
- **LC input mux** `lutff_0/in_0`, bits `B0[26] B1[26] B1[27] B1[28] B1[29]` = b1..b5:
  track index = 4·b1 + 2·b2 + b3, group = b3 + 2·b4, b5 = enable. `00000` = unconnected.
  in_0 and in_2 see the 16 tracks with even index in groups 0/2 and odd in 1/3; in_1 and in_3 see the
  other 16. in_3 also loses `local_g0_1` to the carry chain. Input 2 can additionally be driven by the
  LUT cascade bit (col 50); the compiler keeps it 0 so each pin has one driver.
- **Local track mux** `local_g0_0`, bits `B0[14] B1[14] B1[15] B1[16] B1[17]` (B1[17] = enable):
  own LC0 `10001`, bnr `11001`, bot `00101`, lft `10101`, top `01101`; the other 11 values select span
  wires (forbidden for local graphs).
- **Track rules**: (1) the output of LC i (any tile) only enters a tile on the 4 tracks `local_g*_i`;
  (2) groups 0/1 accept own, bot, bnr, lft, top; groups 2/3 accept own, rgt, tnl, tnr, bnl. So from one
  neighbour direction, a given LC index has only 2 tracks.
- Neighbour offsets (from the chipdb): bnl (−1,−1), bnr (+1,−1), bot (0,−1), lft (−1,0), rgt (+1,0),
  tnl (−1,+1), tnr (+1,+1), top (0,+1).

## Compiler pipeline
1. Placement: simulated annealing (`place`), so every edge stays within the 3×3 tile neighbourhood.
   (Bug fixed: node id 0 is falsy in Python; use `is not None`.)
2. Per-tile routing (`route_tile`): a backtracking search assigning sources to tracks and logical
   inputs to physical pins. The truth table is permuted to match the pins (`physical_lut`).
   Randomness is seeded per tile (`tile_rng`), so untouched tiles keep identical bits. A `prefer`
   argument keeps previous track and pin choices (minimal diffs). `budget_steps` defaults to 20,000.
3. Write bits, clock select, LUT, DFF. The template supplies IO, clock and ColBufCtrl.
4. Decompile (`decompile`) uses the generic IceStorm database plus wire tracing, independent of the
   compiler's tables.
5. `simulate_compare`: yosys simulation of a reference Verilog model of the graph vs the `icebox_vlog`
   netlist of the bitstream; every node output, every half-cycle. A node with no inputs and no consumers
   is omitted by icebox_vlog ("unobserved", not an error).

## Neutral variants
The same graph can be encoded with different tracks and pins. Example: edge A→C via `local_g1_0` +
pin in_3 + LUT 0xCC00, or via `local_g0_0` + pin in_0 + LUT 0x8888. 13 bits differ, and both simulate
identically. Useful as mutations that change bits without changing behaviour.

## Graph-level mutations → bit diffs (with prefer routing)
| Mutation | Bits changed (example) |
|---|---|
| change a node's function | 8 (LUT only) |
| toggle register | 1 |
| add a node fed by an existing node | 16–25, one tile |
| rewire one edge | 5 |
| remove a leaf / an edge | 8–25, one tile |

Only the touched tile changes.

## Why candidate edges get rejected (dense packing)
Replaying the maximum-density generator over 120 tiles: 3,190 candidates, 309 rejected (9.7 %):
- 308 for **track capacity**: e.g. 5 different LC6 sources needed but only 4 `_6` tracks exist, or
  3 sources from group-0/1 directions;
- 1 for pin reach;
- 0 for router search limit.
A rejection is not a collision; the router refuses rather than share a track. In the full-fabric test
the generator simply picked another source. For a fixed target graph: move a node (different LC
index or tile), reject the mutation, or use spans.

## Scale results (offline)
- Self-test: 10 random graphs, 6–96 nodes. Decompile = compile, icepack deterministic, 0 sim mismatches.
- Full fabric: 5,280 nodes. Normal density 13,156 edges; maximum density 21,120 edges (every LC input
  used; 18–30 of 32 tracks per tile). All 8 checks pass: unique placement, no stray bits, no
  spans, no multi-driver nets, colbuf repair touched only ColBufCtrl, deterministic pack,
  decompile = compile, simulation match.

## Combinatorics (4 nodes, any-to-any incl. self)
Per node 2^16 functions × 2 (register) = 2^17; 4 nodes → 2^68 ≈ 2.95 × 10^20 configurations
(16 possible edges; edge present iff the function depends on that input). Without combinational loops:
1.87 × 10^19 (6.3 %). All 65,536 edge topologies route, both in one tile and in a 2×2 tile block.
