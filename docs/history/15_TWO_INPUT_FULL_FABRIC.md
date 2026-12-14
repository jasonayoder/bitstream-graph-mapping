# Two-input nodes, per-node input choice, full fabric (mode 1) — design, verification, hardware plan

Status (2026-12-01): **implemented, verified offline, and hardware stages H0–H5 all PASS on board C =
0DD72323B12CBB01** (user go-ahead 2026-12-01; boards A/B run the Thompson experiment).
Code: `tone/twoin.py` (genome, template, compiler, model, test genomes), `tone/twoin_check.py` (offline
checks → `TWOIN_CHECK.md`), `tone/twoin_hw_tests.py` (staged hardware tests, `--dry-run`),
`tone/evolve_grid.py --grid twoin` (evolution loop). Mode background: docs/13 (mode 1).

## Design as built (defaults; all are Config options — **please confirm or change**)
| Item | Choice | Notes |
|---|---|---|
| Grid | 22 × 30 nodes = every logic tile of the fabric (x 1–5, 7–18, 20–24; y 1–30) | one node per tile |
| Layer | LC0 in every tile (1 layer) | other 7 LCs empty (stage-7 choice 9: surroundings constant); more layers possible later |
| Edges | dead-end, constant 0 | LUT folding; torus not implemented for this mode yet (folded torus works per docs/13) |
| Input | pin 26 → input buffer LC7 in tile (15,30) → N face of node (u 13, top row) | same scheme as the Thompson mode |
| Output | node in tile (18,30) (u 16, top row) → pin 27 | 2 switches |
| Genome | 9 bits/node: A (2), B (2), f (4, out = f[a + 2b]), reg (1, clocked runs only) → **5,940 bits** | A = B gives a 1-input node |
| RAM columns | 120 fixed span paths ((5,y)↔(7,y), (18,y)↔(20,y), both directions, all rows) on reserved local tracks | found by PathFinder; all single-hop (driver + track mux) with one layer |
| Build | per candidate only LUT/DFF bits, LC input muxes, neighbour track muxes (precomputed table of all 16 (A,B) per node) | 0.07 s per candidate |

## Offline verification (`.venv312/bin/python tone/twoin_check.py`, ~10 min) — ALL PASS
- Template: contention 0; **no stray span/routing switch** besides the 120 crossing paths and the two IO
  routes; colbuf invariance OK; all 16 (A,B) combinations routable for all 660 nodes.
- **New net tracer** (follows *active* buffer/routing switches through spans; replaces the decompile
  limitation of docs/14 issue 4): every node input pin is driven by exactly the intended source LC for 6
  random genomes (with loops) and for a genome reading **all 120 crossings**; the input buffer is driven by
  pin 26's IO cell.
- Pin-level simulation (icebox_vlog + yosys) == node model, exact per clock cycle, for loop-free genomes
  (W/N family with a propagating chain, W/S, E/N; with and without registers) and both serpentine paths.
- Interlock S3 + S4 + size pass on every bitstream; the hardware-test dry run builds all 22 test bitstreams.
- Loops: random genomes contain combinational loops (like the Thompson mode); they cannot be simulated
  cycle-exactly, so their correctness rests on the tracer (structure) + LUT comparison.

## Hardware test plan (one board, one stage at a time, health check after every stage, stop at the first unexpected result)
Preconditions: a free board (not A/B) with the user's go-ahead; `firmware/health_check_serial.sh <serial>`
passes; `.venv312/bin/python tone/twoin_hw_tests.py --stage all --dry-run` passes.

| Stage | What | Expected (pass criteria) | Proves |
|---|---|---|---|
| H0 | health check | ring16 PASS | board ok |
| H1 controls | const0, const1, short wire (input → 3 nodes → output) clk on/off, inverted short wire, registered short wire | const0: high = 0, 0 edges; const1: high = 1, 0 edges; wires: high 0.45–0.55 for both tones, fitness < 0.01; saves the short wire's edge counts as reference | IO paths, LUT encoding, input buffer, DFF |
| H2 serpentines | phase 0, phase 1, phase 0 inverted (clk off), phase 0 clk on | copy behaviour as H1 **and edge counts within ±3 of the short wire's** (a broken or glitchy crossing gives a constant output or extra edges) | 114 of 120 crossings + ~650 nodes per path on real silicon |
| H3 random | 6 random genomes × clock on/off | status ok for all (no output expectation); then health check | loops/oscillators are harmless |
| H4 calibration | `calibrate_wire.py` adapted to this grid's short wire (or run raw fitness) | k1/k2 like the Thompson grid (~1e-4) | fitness baseline |
| H5 evolution pilot | `evolve_grid.py --grid twoin --pop 6 --max-gens 2 --modes clocked` then `--resume --max-gens 3` | runs, logs, checkpoint/resume, reservation extension; health check after | loop ready for long runs |

The 6 crossings not used by the serpentines (rows 1, 29, 30 edge cases) are covered by the tracer only;
an extra hardware path for them is possible but needs a bespoke route (input/output sit on the top row).

## Hardware results (board C, 2026-12-01, health check after every stage: all PASS)
| Stage | Result |
|---|---|
| H1 controls | 6/6 PASS: const0 low, const1 high (0 edges); short wire clk on/off, inverted, registered: high 0.5000, edges A 2501 B 24990, fitness 5–6e-5 |
| H2 serpentines | 4/4 PASS: phase 0, phase 1, inverted, clk on — **edge counts identical to the short wire** (2501/24990): 114 crossings + ~650 nodes per path work on silicon |
| H3 random | 12/12 status ok: constants, one ~16–20 MHz oscillator (≈49 M edges per 2.5 s); board healthy after |
| H4 calibration | `calibrate_wire.py twoin` → `tone/calibration_0DD72323B12CBB01_twoin.json`: k1/k2 − 1 = −8.0e-5 (Thompson grid −6.7…−7.5e-5); same pattern: copy → ~1e-5, inverted copy and constant-high → ~8e-5 |
| H5 pilot | `evolve_grid.py --grid twoin --pop 6`, 2 gens + resume to 3, calibrated, reservation extension, checkpoints, best bitstreams: OK (~9 s per evaluation with 1 verifier worker) |

**Physical finding (H2):** a ~650-node buffer chain is not a perfect copy: H(10 kHz) = 0.4989 vs H(1 kHz) =
0.4999 → fitness ≈ 0.001, i.e. ~100 ns of rise/fall delay asymmetry accumulated along the path, shortening
every high pulse by a fixed time (effect ∝ frequency). Long chains therefore give a real, graded
frequency-dependent signal — a plausible stepping stone for evolution in this mode.

## Differences from the Thompson-cell mode worth knowing
- No pass-through routing: a node has one output (its LUT) seen by all four neighbours.
- 6.6 × as many nodes and 3.1 × as many genome bits; same evaluation time per individual (~6.5 s).
- No fixed inversion in the node (f chooses); the Thompson mode's output inversion option does not apply.
- Calibration must be measured per grid (the copy circuit differs).

## Issues / lessons from building it (also for later modes)
1. Serpentine coverage: a snake that covers every row leaves no free lane back to the output; fixed by a
   dedicated return column (u 21) and two phases with opposite row parity.
2. Random loop-free test genomes mostly give a constant output (the input sits on a top-edge N face): use
   a family that flows from the input to the output (W/N) and force a propagating chain.
3. `evolve.py` is frozen while runs r2c/r2n use it (the runner re-launches it each chunk; editing it would
   change a live experiment); the grid-generic version is `evolve_grid.py`, to be merged later.
