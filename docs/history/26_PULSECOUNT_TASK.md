# 26 Pulse-count (target frequency) task and evolution from the VarMax circuits (2026-12-09/10)

Continuation of BitstreamEvolution's pulse-count experiments (desired_freq) inside bgm. Code: `src/bgm/tasks/pulsecount.py`,
`seed_genomes`/`seed_mutants`/`seed_flips` (config + `Runner.seed_population`), `tools/pulsecount_check.py`, config
`configs/hw_pulsecount_fabric8_noinput_clockless.yaml`, tests `tests/unit/test_pulsecount.py`. No new firmware: the tone3/tone2
state's hardware-timed edge counter (`tonesrc=none`, `report=edges`, `settle_us=0`, one lead segment + N contiguous windows).

## Fitness
e = worst window |ln(f_i / f_target)| (dead window: e = 12); fitness = 0.8 / (1 + (e/tol)^2) + 0.2 max(0, 1 - e/ln 1e4), tol = 0.03.
SOLVED = held-out (10 x 500 ms) worst-window error <= 3 %.

## Hardware check (board I, `runs/pulsecount_check/check.json`)
Known clocked counters: relative error 2e-6 ... 1e-6 from 24 MHz to 75 kHz, 6e-5 at 30 kHz, 4e-4 at 1.5 kHz (counting resolution); window
length 5 ms ... 1 s gives the same frequency (spread 2e-4 -> 1e-6); constants -> 5/5 dead windows, fitness 5e-6; matching target -> 1.000.

## Evolution (board I, microbial pop 32, 1,500 evaluations, one run each)
| Target | Start | Best fitness | Closest circuit | Solved |
|---|---|---|---|---|
| 1 MHz | rep2 circuit + 31 mutants | 0.198 | 0.91 MHz, worst window 42 % off, spread 44 % | no |
| 1 MHz | run-1 circuit + 31 mutants | 0.151 | 9.8 MHz, stable (spread 0) | no |
| 1 MHz | random | 0.167 | 4.6 MHz, stable (spread 2 %) | no |
| 10 MHz (positive control) | run-1 circuit + 31 mutants | 0.607 (held-out 0.615) | 10.22 MHz, worst window 2.9 %, spread 1.7 % | **yes, 40 generations / 600 evaluations** |
| 5 MHz | random | 0.268 | 5.36 MHz, worst window 10 %, spread 4 % | no (874 evaluations) |

Reading: seeding from an evolved circuit helps when the target is near its natural speed (10 MHz solved in 40 generations from the
17 MHz seed) and traps it in a stable fast optimum when far (1 MHz); the rep2 seed reached near 1 MHz only as an unstable chaotic
oscillator. Single runs, one seed each: indications, not rankings. Note: the die-temperature column in these runs is contaminated by
FPGA activity (doc 25 correction).

## Oscillation MAP-Elites (board I, 2026-12-10; `configs/hw_oscillation_me_fabric8_noinput_clockless.yaml`)
Behaviour = log10 mean frequency (46 bins of 0.1 decade, 1 kHz–40 MHz) × nodes in the output cone (16); objective =
consistency 1/(1 + spread/0.01) over 5 × 200 ms windows; warm start from 153 historical circuits (one per cell, re-measured).
10,016 evaluations in 7.9 h: **591/736 cells (80 %)**, QD score 146, best consistency 0.97. Small cones (1–3 nodes) never
go below ~3 MHz. Data: `results/2026-12-10_qd_oscillation_boardI/` (archive figures, validation, warm-start pool).

**Validation** (`tools/validate_archive.py`, 10 × 500 ms, the 388 elites with training consistency ≥ 0.034 — spread ≲ 30 %):
| Training frequency | Elites | Moved to another cell | Median consistency train → re-measured | Spread < 3 % train → re-measured |
|---|---|---|---|---|
| 10–40 MHz | 95 | 6 | 0.90 → 0.69 | 95 → 93 |
| 3–10 MHz | 70 | 27 | 0.67 → 0.30 | 50 → 42 |
| 1–3 MHz | 26 | 19 | 0.08 → 0.03 | 6 → 1 |
| 100 kHz–1 MHz | 49 | 38 | 0.12 → 0.04 | 1 → 0 |
| 1–100 kHz | 148 | 128 | 0.07 → 0.02 | 1 → 2 |

- Above ~3 MHz the archive is real: frequencies reproduce (median ratio 0.99) and almost all steady elites stay steady; the
  consistency values shrink (selection kept the luckiest of noisy measurements).
- Below ~3 MHz the elites are erratic: most land in another cell on re-measurement (the kHz ones read 41 % faster with the
  longer windows), and only 1 steady (< 3 %) circuit remains between 100 kHz and 3 MHz. Their "frequency" is not a stable
  property; the low-frequency half of the archive is stepping stones, not results.
- Closest to 1 MHz after validation: 1.9–2.5 MHz circuits with 4.5–6 % spread (ranks 139, 147, 154) — the seeds for a
  stepping-stone pulse-count run (not run yet).
- **Two elites hung the tone3 firmware** during the long held-out measurement (rank 253: ~1 kHz, 4-node cone; rank 391:
  ~3.6 kHz, 8-node cone): no result, board stuck in `flashing_default`, recovered by `docker restart icefarm-worker-1`,
  all 9 boards healthy afterwards. Genomes kept (`hang_elite_rank253.json`, `hang_elite_rank391.json`) for a firmware
  investigation. The 200 lowest-consistency elites (spread > ~30 %, mostly kHz) were not validated to avoid further hangs.
- Figure `archive_validated.png`: colours = re-measured consistency for validated cells, training value for the rest;
  arrows = the elite moved to another cell.
