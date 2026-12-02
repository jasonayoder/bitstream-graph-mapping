# Decisions, open questions, future directions

## User decisions so far
| Topic | Decision |
|---|---|
| Boards | Use **one and only one** board, via iCEFARM (never direct serial) |
| Firmware on boards | Comes from iCEFARM; reuse its pulsecount state |
| Clock | Easiest for now: free-running 48 MHz. TODO: explore stepped vs free-running |
| What "effective" means | (a) hardware matches simulation of the graph, (b) the graph implements a target function, (c) placement-independent. Board-to-board sameness is not a first goal |
| Observability | Pulse counts first (existing firmware) |
| Inputs | Self-running (clock-only) circuits first |
| Pass rule | Small tolerance. Option A applied: [−0.1 %, 0 %] + slack |
| Loops | Start with registered digital logic; later disable clocks and allow Thompson-style evolution |
| Measurement window | Option A now; prepare Option C (v2); test it incrementally on one board with a safety net |
| Route A vs B | Route A first; **route B applied 2026-11-27** with the user's go-ahead (`pulsecount_v2`) |
| Tone task: pin (2026-11-27) | Tone input on **FPGA 26 / GPIO 24** (same IO tile as the output pin 27) to start; design so the pin can be made configurable later (option D) |
| Tone task: sequence | **The client generates the explicit segment list; the firmware only plays it** (option E). Default policy B = balanced random order with a minimum switch count and random lengths; policy C = Thompson's fixed 5+5 × 500 ms, for reproduction. Note (stage 0e): no sequence policy stops a toggle-on-change circuit; see docs/09 section 10 |
| Tone task: randomness | Both available: one seed **per generation (default)** or a new sequence per evaluation |
| Tone task: fitness | **Thompson's eqn. 1** (polarity-free, k1/k2 calibrated so passthrough = 0), with his policy C (5+5 × 500 ms, random order) — decided after reading the paper. C and D kept for later. Toggle-on-change accepted, as in the paper |
| Tone task: clock | B = firmware supports clock on/off from day one; the loop-capable (clockless) genome/compiler is designed in parallel. When on: 48 MHz ÷ n divider (4b option B). Random phase per switch not now |
| Tone task: timing | D = start at Thompson's 1 kHz vs 10 kHz, 10 × 500 ms, then a planned sweep down (5 s → 0.5 s → 0.05 s) |
| Tone task: readout (2026-11-27) | **B ii**: digital readout now; analog readout via J3-9 → J3-19 (ADC1, plain wire: raw, also fixes VarMax on that board) and J3-9 → 10 kΩ → J3-37 (ADC3) + 100 nF to J3-31 (integrator) on board C47D0549D1C3DCA2 at the next site visit (docs/09 section 11) |
| Tone task: readout default (2026-11-28) | **Dithered** (`tonesrc=gpout`) in the client by default; PWM (locked) on request (docs/12) |
| Tone task: toggle-on-change | Accepted, as in Thompson's polarity-free fitness (no mitigation) |
| Tone task: testing | Very cautious: smallest possible sanity checks, one at a time, each with a go-ahead and a health check (plan: `docs/09_TONE_DISCRIMINATION_PLAN.md`) |
| Downloads | Show links for approval first |
| Grid modes (2026-11-29) | Desired genome layouts, recorded as goals (docs/13): **(1) two-input, per-node choice of 2 of N/E/S/W; (2) four-input, alternating LC by column (≤ 50 %); (3) four-input, skewed grid (≤ 100 %)**; plus a single-input mode for completeness. Other choices (size, boundaries, I/O, algorithm) still open |
| Grid regions and edges (2026-11-29) | Wanted: region modes **center** (12 × 30) and **full fabric** (22 × 30) with any M × N inside; RAM-gap links on spans at the same rows; edge mode **dead-end or torus**. Study result (docs/13): all feasible; torus by folding; gap crossings need multi-hop spans; zigzag found as a rectangular 100 % 4-input layout |
| 100 % four-input mode (2026-11-29) | **Zigzag** instead of skewed (rectangular footprint; docs/13). Skewed kept for reference only |
| Boards beyond one (2026-11-30/12-01) | User approved: board A C47D… (r2c clocked) and B EFB5… (r2n clockless) for continuous Thompson runs; board C 0DD7… for the mode-1 tests and the r2c re-test; board D 776A… for the digital-task pilot |
| Continuous Thompson runs (2026-11-30) | Calibrated fitness (per board), raw logged; check in every 6 h; diversity metrics added 2026-12-01 |
| Digital task pilot (2026-12-01) | Delay line d = 8 first; Q-a approved (new `stream` firmware, iCEFARM image change, board D); Q-b DEAP GA; Q-c zero start (episodes back to back); Q-d 1 MHz stepped clock; Q-e no C++ simulator comparison yet (docs/17) |
| Modular system (2026-12-01) | Wanted: config-file driven, DEAP + QD support, user's digital tasks + new behaviours; user wants to be closely involved in design and code (docs/16 draft) |
| bgm v1 (2026-12-02) | 24 decisions for the modular system and repo restructure: docs/19 (authoritative) |
| Git (2026-12-01) | Local repo now; the user creates the remote and provides it |
| Thompson cell mode (2026-11-29) | Add a mode matching Thompson's XC6216 cells (function unit + 4 directional outputs with pass-through), torus optional so it can match or not match Thompson. Implemented as 5 LCs per tile; routability verified (docs/13) |
| Stage 7 first experiment (2026-11-29) | **Thompson cell** mode, **10 × 10**, **top of center island, right-aligned** (x 9–18, y 21–30); **dead-end** edges reading **0 on all sides**; output = top-right cell's N-out (local to pin 27, IO tile (18,31)); input = pin 26 into a top-edge cell's N face a few cells left (exact cell to fix in the template) |
| Stage 7 clock (2026-11-29) | **Clocked and clockless runs in parallel** (alternating on the same board) |
| Stage 7 genome (2026-11-29) | **Thompson-level encoding** (~18 bits/cell: F input choices + function + 4 output selectors with optional inversion; compiler expands to LUT bits) **+ 1 register bit per cell, active in clocked runs only** (forced off clockless) → ~1,900 bits |
| Stage 7 surroundings (2026-11-29) | Everything outside the evolving circuit **left unconfigured/constant**, identical for every candidate |
| Stage 7 algorithm (2026-11-29) | **DEAP** with our own generation loop around the iCEFARM evaluation; **Thompson's GA first** (pop 50, 1 elite, linear rank selection best = 2× median, one-point crossover 0.7, ~2.7 flips/genome); loop configurable for (1+λ) etc. later. DEAP install from PyPI pending the user's OK |
| Stage 7 budget (2026-11-29) | **Time-boxed overnight runs** (~8–10 h, checkpointed, resumable) |
| Stage 7 noise (2026-11-29) | **Re-evaluate every individual incl. the elite each generation** with that generation's sequence; no averaging |
| Stage 7 logging/stop (2026-11-29) | **Full log** each generation (genomes, fitness, per-segment readings, seed, board, clock mode, RP2350 temperature, best bitstream, DEAP checkpoint). Stop at the time box (choice 11) and on anomalies (standing rule); no fitness-target stop chosen |

## Open questions
- ~~Why v2 s3 reads 0 pulses~~ **Resolved 2026-11-26**: pico-ice-sdk loads the FPGA via a PIO SM on pio1/pio0; s3 starved it (docs/05).
- ~~The true RP2350 GPIO ↔ FPGA pin map~~ **Resolved 2026-11-26** by measurement (docs/03): the pinout diagram was right, the "schematic text" map was wrong.
- Whether the USB hubs support per-port power switching (remote power cycling).
- Board-to-board variation (needs more than one board, when the user allows).
- ~~When to apply route B~~ **Applied 2026-11-27** (s3e); `tone` state added 2026-11-27, dithered tone 2026-11-28.
- Analog readout wiring on board C47D0549D1C3DCA2 (J3-9→J3-19 wire, J3-9→10k→J3-37 + 100 nF): at the next site visit (docs/09 §11).
- Real analog drift between segments (decides how much the analog readout helps; docs/11).
- Evolution configuration (stage 7): decided 2026-11-29; input cell = u 6 (x 15) on the top edge; DEAP installed. Run r1 done (docs/14).
- Fitness/sequence fixes for future tone runs (docs/14: noise-aware fitness, dead-band, settle window against the start-up transient, counterbalanced sequences): user to decide.
- r2c deciding test: re-measure its top genomes on board A (needs a short pause of r2c).
- Modular system questions Q1–Q20 (docs/16).

## Future directions (discussed)
- Inputs: RP2350 drives FPGA pins → span route to any LC (reverse routing), for truth-table tests.
- Stepped clock and cycle-exact traces; variable or no clock (Thompson phase).
- Waveform capture with PIO (logic-analyser style); RP2350 temperature logging.
- Option D firmware: reciprocal (period) timing for fast, precise frequency measurement.
- Higher-level mutation operators: add/remove/split/merge nodes, rewire, neutral moves (track/pin
  choice), module duplication (tile copy); routability repair (move node or reject).
- Edges across the RAM-column islands need spans and a contention-aware router.
- Compiler: allow combinational loops as an option; timing awareness for long combinational chains.

## Finding (2026-11-27, batch 3): edge-count fitness cannot tell many functions apart
With two square-wave inputs (periods 8 and 14), AND, OR, NAND, NOR, A·¬B and ¬A·B all give the same
rising-edge rate (5 edges / 56 clocks), and XOR = XNOR (9 / 56). A LUT mutation AND -> OR therefore
changes 8 bitstream bits but **no measurable count**. For evolution with pulse-count fitness this means
large neutral plateaus; consider richer measurements (several windows, duty cycle, phase between
outputs, or inputs with asymmetric patterns). Batch 3 chose functions and mutations whose rates differ.
Also: batch 2's "non-maximal" LFSR taps (5,4,3,2) are in fact maximal (period 31, same rate as (5,3)).
And: a 10-bit counter with a shared wrap detector does not fit a 2×2-tile block (local-routing fan-out);
a pipelined divider chain (fan-in/out ≤ 3) does.
