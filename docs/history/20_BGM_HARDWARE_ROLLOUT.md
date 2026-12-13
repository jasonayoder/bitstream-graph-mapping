# 20 bgm hardware rollout (2026-12-03)

The user asked (2026-12-03 00:40) to roll hardware work out slowly without loading the memory, while the host RAM
fault ([19](19_HOST_RAM_FAULT.md)) is unresolved. Rules: one board (C, 0DD72323B12CBB01), one stage at a time,
`tools/hw_guard.sh` (no new segfault since 2026-12-02 01:30, ≥ 16 GB available) before and after every stage, health
check per stage, stop at the first unexpected result. Legacy runs stay stopped; the stream2 image stays unapplied.

| Time | Stage | Result |
|---|---|---|
| 00:42 | guard + `tools/memchk.py 2` | OK, 0 mismatches |
| 00:44 | H0 health, H1 stream `twoin` fabric8: reference delay line + constants + 8 random genomes | **PASS**: hardware = Step() model bit for bit, reference BA 1.0 |
| 00:50 | H2 own/0 + pin gene, H3 zigzag / alt4 / onein | **PASS** (4/4) |
| 00:56 | H4 tone state: Thompson wire / constants | **PASS** (wire ~50 % duty, constants 100 % / 0 %) |
| 01:02 | H7 all reference circuits on hardware (held-out stream) | **PASS 11/11**: delay line, seq-detect 10/101/1101/11010, pulse counter k = 1/2/3, debounce m = 2/3, tone-discrim T = 8 — every one = model bit for bit, held-out 1.0 |
| 01:02 | H7 evolved seq-detect 1101 genome (sim run of 2026-12-02) | **0.974 on hardware = 0.974 in sim**, outputs equal bit for bit (its model has oscillation-free loops: not fully converged in 50 sweeps, same values) |

| 01:12 | bgm hardware evolution run started on board C: seq-detect 10, core arm, microbial, 3 h (runs/hw-seq10.log) | running (gen 65: best 0.831 at 01:43) |

**"Test all hardware implementations" (user, 2026-12-03 ~01:15)** — further stages on board E (34F650D6EEA51406), F for
the pool, while the run occupies C (`tests/hw/test_more_hw.py`):
| Stage | Result |
|---|---|
| H8 full-fabric `twoin` 22×30 with RAM-column crossings, output at x = 18, 3 (W-going crossing), 22 (E-going): flood genome (comb) = x, registered flood = exact BFS-distance delay, constants | **PASS 3/3**, = model |
| H9 `thompson` on the stream state: wire, inverted wire, registered wire, constants, 10 random | **PASS** (converged ones = model) |
| H10 pin gene: all 63 output routes | **PASS 63/63** |
| H11 `tone-analog` task through the runner on hardware (thompson, tone backend, 2 generations + held-out) | **PASS** after a fix: the runner's validation called the digital-only held-out scorer (offline test added) |
| H12 pool of two boards (E, F): round robin, same genomes | **PASS** after a workaround: iCEFARM's `ControlDatabase.extend` returns only `data[0]` (the first row), so a multi-serial extension extends every board but lists one; bgm now extends board by board (upstream bug to report) |
| H13 checkpoint/resume of a hardware run | **PASS** |
| H14 MAP-Elites on hardware (seeded reference, 3 iterations) | **PASS** |

| Later stages | Result |
|---|---|
| per-board strategy (CLI, boards E + F, one process each) | **PASS** |
| clockless tone through bgm (thompson, `clocked: false`) | **PASS** (registers disabled by design: the registered wire copies the tone too) |
| seq-detect 10 hardware evolution run (board C, 3 h, 408 generations, 5,879 evaluations) | **not solved**: held-out 0.837 (plateau 0.835 from gen ~170); health PASS; `results/2026-12-03_hw_seq10_fabric8_core/` |
| 04:18 stream2 image applied (APPLY.md procedure) | 8 ReadyState, 0 worker errors, health 8/8 PASS |
| H6 stream2 multi-output probe (board E) | **PASS** — pins 27 = x, 18 = NOT x, 9 = x, 19 = x(t-1) bit for bit; temp_c 27.4 °C |
| H1 regression on stream2 | **PASS** |

**Hardware vs model at scale (offline analysis of the seq-detect 10 run):** the same configuration and seed in
simulation reached held-out 0.942 (hardware 0.837). The runs are identical until generation 3, evaluation 6: a genome
whose output cone contains an oscillating combinational loop scored 0.488 on hardware and 0.500 in the model; from
there selection differs. In a random sample of 800 hardware evaluations, **all 718 genomes whose model settles score
exactly the same on hardware**; of the 82 with oscillating loops, 74 differ. So hardware evolution meets real
oscillator behaviour that the model cannot predict; one seed per arm says nothing about which arm is better.
Option for later: a config switch to penalise or exclude non-settling genomes in sim runs (sim-to-hardware transfer),
and a hardware re-test of oscillating elites (noise).

**Re-test of elites (10:20, boards C and E):** the 12 best distinct genomes of the seq-detect 10 run (8 whose model
output does not settle, 4 that settle) re-evaluated 3× on board C and 1× on board E: every one scores its recorded
0.835 every time, on both boards (`results/2026-12-03_hw_seq10_fabric8_core/oscillating_retest.json`). For these elites
the hardware is deterministic and board-independent; the model's "oscillating" flag is pessimistic for them (their
loops likely settle into a stable state on silicon, or the oscillation never reaches the output).

**Multi-seed comparison, seq-detect 10 (13:20):** simulation, same configuration and budget (5,879 evaluations),
5 seeds: held-out 0.942, 0.498, 0.942, 0.500, 0.942 (3/5 reach 0.94, 2/5 stay at chance; none ≥ 0.95). Hardware seed
20261203: 0.837. A second hardware seed (20261204) started 13:18 on board C (`runs/hw-seq10-s2.log`).

**Second hardware seed (20261204, 13:18–16:20, board C):** 411 generations, held-out 0.490 (best 0.518): stuck at
chance like the two failing sim seeds; health PASS (`results/2026-12-03_hw_seq10_fabric8_core_s2/`). Tally at the
same budget: hardware 1/2 seeds leave chance (0.837), sim 3/5 reach 0.942. **Third hardware run (seed 20261205, which
reaches 0.942 in sim) started 16:25, 5.5 h wall budget** (`runs/hw-seq10-s3.log`).

**Third hardware seed (20261205, 16:25–21:55, board C):** 750 generations, 10,810 evaluations; held-out 0.942 from
generation 50 on (train 0.946 plateau) — the same value as the sim run of this seed; not solved (< 0.95); health PASS
(`results/2026-12-03_hw_seq10_fabric8_core_s3/`).

## Final summary (2026-12-03 22:20)
- **All hardware implementations of the plan pass on real boards:** H0–H14 + H6 (every mode = model; full fabric with
  RAM crossings; all 63 pin-gene routes; tone controls clocked and clockless; analog task through the runner; pool,
  per-board, resume, MAP-Elites), all 11 reference circuits held-out 1.0 on hardware, stream2 firmware applied (M7)
  with multi-output + temperature verified.
- **Hardware = model** for every genome whose model settles (718/718 sampled); model-"oscillating" elites are
  repeatable on hardware and across boards.
  *Addendum 2026-12-13:* re-simulating all 5,879 evaluations of the seq-detect 10 run (`tools/analysis/hw_vs_model.py`)
  gives 5,358 of 5,359 settling genomes equal; the one exception was evaluated once and is not re-tested
  (`results/2026-12-03_hw_seq10_fabric8_core/README.md`).
- **seq-detect 10, core arm, microbial, same budget:** hardware seeds 0.837 / 0.490 / 0.942 (third with 2× budget);
  sim seeds 0.942 / 0.498 / 0.942 / 0.500 / 0.942. Same picture on both: a run either reaches a ~0.94 plateau or stays
  at chance; nobody reached 0.95 in this budget. The sim-successful seed was also successful on hardware.
- Fixes found by hardware testing: runner held-out step for analog tasks; iCEFARM multi-serial `extend` returns one
  row (workaround: per board); forkserver verifier pool (scripts need a `__main__` guard).
- Host: no segfault since 2026-12-02 01:29 under the low-memory regime (~7.5 GB used); the RAM fault is still
  unresolved (memtest86+ pending). Legacy runs r2c/r2n/d8a remain stopped (user decision, M8).
- Suggested next steps: a plateau-breaking change for seq-detect 10 (larger population, MAP-Elites, or the
  oscillation penalty in sim followed by hardware confirmation); the remaining suite tasks on hardware; M8.

Memory stayed at ~7 GB used, 23.6 GB available throughout; no segfaults. Fix found on the way: the hardware
backend's verifier pool now uses `forkserver` (fork from the threaded iCEFARM client could deadlock).
Per-stage records: `results/hw_references.jsonl`.
