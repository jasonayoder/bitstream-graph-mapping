# 21 The task suite on hardware (2026-12-04)

User request (2026-12-04): "Run all the tasks on the hardware, and see if you can surpass the plateau with QD or larger
population sizes." Setup: 8×8 core arm (`twoin`, own/0 inputs, pin gene), stream firmware (stream2) at 1 MHz, every
bitstream S3 + S4 verified, `tools/hw_guard.sh` before every run, health check after every run. Queues
(`tools/hw_suite.py`): board C, E, F, G, H in parallel, 2.5 h wall budget per setting, stop when solved.
Algorithm: microbial ring GA, **population 128** (the most robust arm of the sweep below). Training/held-out seeds as in
the suite (`seed: 20261204`). Pulse counters are scored at the pin (no node traces on hardware), `reset: stream`.

## Hardware runs
| Task | Board | Evaluations | Held-out | Solved | Notes |
|---|---|---|---|---|---|
| seq-detect 10 (falling edge) | C | 1,910 | 0.942 | no | the familiar 0.94 plateau, reached quickly |
| delay line d = 8 | E | 1,910 | 0.488 | no | no progress (as d8a in November) |
| seq-detect 1101 | F | 1,910 | 0.857 | no | |
| seq-detect 11010 | G | 1,910 | 0.753 | no | |
| debounce m = 2 | H | 1,910 | 0.900 | no | partial-credit level noted by the suite (copying the input late ≈ 0.90) |
| pulse counter k = 1 (pin scoring) | C | 2,429 | 0.501 | no | at chance |
| seq-detect 101 | E | 2,429 | 0.881 | no | |
| pulse counter k = 2 (pin scoring) | F | 2,429 | 0.492 | no | at chance |
| pulse counter k = 3 (pin scoring) | G | 2,429 | 0.506 | no | at chance (pin-only scoring gives no credit for partial counters, as the suite notes) |
| debounce m = 3 | C | 4,551 | 0.713 | no | (round 3 ran with 2 boards: ~2× faster per board) |
| tone discrimination T = 8 | E | 4,551 | 0.525 | no | |

Throughput: five parallel runs share the host CPU (compile + S3/S4 per bitstream), so each run reached only ~1,900
evaluations in 2.5 h (one board alone: ~5,900 in 3 h). All health checks PASS; no segfaults; ~10 GB memory used.

## Simulation sweeps (falling edge, seq-detect 10)
5,879 evaluations (the single-board hardware budget), 5 seeds:
| Configuration | Held-out per seed | Mean | Solved |
|---|---|---|---|
| microbial pop 128 | 0.826, 0.826, 0.826, 0.826, 0.942 | 0.849 | 0/5 |
| microbial pop 32 | 0.942, 0.498, 0.942, 0.500, 0.942 | 0.765 | 0/5 |
| microbial pop 32, 4 flips | 0.498, 0.507, 0.826, 0.500, 0.942 | 0.655 | 0/5 |
| tournament pop 128 | 0.491, 0.826, 0.826, 0.510, 0.510 | 0.633 | 0/5 |
| MAP-Elites (descriptors: active fraction, active registered fraction) | ≈ 0.50 all | 0.501 | 0/5 |
| CMA-MAE (same descriptors, threshold_min 0.5) | ≈ 0.50 all | 0.499 | 0/5 (archive stayed empty: threshold too high) |

40,000 evaluations, 3 seeds:
| Configuration | Held-out per seed | Mean | Solved |
|---|---|---|---|
| microbial pop 128 | **1.000**, 0.942, 0.942 | 0.961 | **1/3** |
| microbial pop 32 | 0.942, 0.498, 0.942 | 0.794 | 0/3 |
| MAP-Elites (descriptors: output duty, toggle rate) | 0.942, 0.490, 0.498 | 0.643 | 0/3 |

First evidence: the plateau **can** be passed — with population 128 and a ~7× larger budget (1 of 3 seeds solved).
Structure-based QD descriptors do not help at all on this task; behaviour descriptors (duty, toggle rate) do no
better than the microbial GA at the same budget. **Decision:** no QD hardware follow-up; the lever that worked is
population 128 with a larger budget (≈ 40,000 evaluations ≈ 18 h on one board — after the planned reboot).

## Summary (2026-12-04 10:55)
- **All 11 settings ran on hardware** (boards C, E–H; 1,910–4,551 evaluations each — the 128,000 of the suite would take
  ~2.4 days per setting on one board). **None solved** in these budgets; best held-out: falling edge 0.942, debounce 2
  0.900, seq 101 0.881, seq 1101 0.857, seq 11010 0.753, debounce 3 0.713; delay line, the three pin-scored counters
  and tone discrimination stayed at chance. Health checks all PASS, no segfaults, ≤ 10.6 GB memory.
- **Plateau (falling edge, sim):** larger population (128) plus a larger budget (40,000 evaluations) **solved it in 1 of
  3 seeds** (held-out 1.0); population 128 at the hardware budget only made results more consistent (0.826–0.942).
  QD did not help: MAP-Elites/CMA-MAE with structural descriptors stayed at chance, MAP-Elites with behaviour
  descriptors (duty, toggle rate) 1/3 seeds at 0.942.
- Every setting has a reference circuit that scores 1.0 on hardware (history/20), so the tasks are solvable on this
  fabric; the limiting factor is search budget / algorithm, not the hardware.
- **Next (after the reboot):** one long hardware run of the falling edge with microbial pop 128 (~40k evaluations,
  ~18 h on one board alone) to confirm the plateau break on hardware; for the counters, the joint scoring needs
  per-node traces — evolve in sim with joint scoring, confirm on hardware; parallel runs should be limited to ~2 at a
  time (host CPU is the bottleneck for compile + S3/S4).
