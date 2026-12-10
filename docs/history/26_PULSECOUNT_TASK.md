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
