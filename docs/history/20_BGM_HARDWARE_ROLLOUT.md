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

Memory stayed at ~7 GB used, 23.6 GB available throughout; no segfaults. Fix found on the way: the hardware
backend's verifier pool now uses `forkserver` (fork from the threaded iCEFARM client could deadlock).
Per-stage records: `results/hw_references.jsonl`.
