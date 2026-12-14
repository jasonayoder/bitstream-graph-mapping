# Pulse count: evolving a circuit that oscillates at a target frequency (2026-12-09/10)

**Question.** Can evolution find a circuit with no input and no clock whose output oscillates at a **chosen**
frequency (1, 5 or 10 MHz)? This continues BitstreamEvolution's pulse-count experiments inside bgm — and asks
whether starting from an already evolved oscillator (the VarMax circuits) helps.

**Setup.** Board I, timed-analog-measurement firmware (then tone3/tone2) used as a hardware-timed edge counter: one
100 ms lead segment, then 5 windows of 200 ms; frequency per window = rising edges / window length (checked
beforehand on known clocked counters: error ≤ 2 × 10⁻⁶ from 75 kHz to 24 MHz). Fitness from the **worst** window's
log error, 0.8 / (1 + (e/0.03)²) + 0.2 · max(0, 1 − e / ln 10⁴) — about 0.6 when the worst window is within 3 % of the
target; solved = the held-out worst window (10 × 500 ms) within 3 %. Mode `twoin` 8×8, own/0 inputs, pin gene, no
input, clockless; microbial GA, population 32, 1,500 evaluations per run. Warm starts: a VarMax circuit plus 31
mutants of it (`seed_genomes`, `seed_mutants`). One run per setting; each subfolder has its config.

## Result
![Best training fitness against evaluations for the five runs: the 10 MHz run from the run-1 circuit reaches the solved level after about 570 evaluations; the 5 MHz run climbs to 0.27; the three 1 MHz runs stay between 0.15 and 0.20](pulsecount_runs.png)

| Target | Start | Best fitness | Closest circuit | Solved |
|---|---|---|---|---|
| 10 MHz (positive control) | run-1 circuit + 31 mutants | 0.607 (held-out 0.615) | 10.22 MHz, worst window 2.9 %, spread 1.7 % | **yes**, after 40 generations / 600 evaluations |
| 5 MHz | random | 0.268 | 5.36 MHz, worst window 10 % off, spread 4 % | no (874 evaluations) |
| 1 MHz | replicate circuit + 31 mutants | 0.198 | 0.91 MHz, worst window 42 % off, spread 44 % | no |
| 1 MHz | random | 0.167 | 4.6 MHz, stable (spread 2 %) | no |
| 1 MHz | run-1 circuit + 31 mutants | 0.151 | 9.8 MHz, stable | no |

**Conclusion.** Seeding from an evolved circuit helps when the target is near its natural speed (10 MHz from the
17 MHz run-1 oscillator: solved in 40 generations) and traps the search in a stable fast optimum when the target is
far (1 MHz); the replicate seed got near 1 MHz only as an unstable, chaotic oscillator. One run per setting:
indications, not rankings. The low-frequency gap was then explored with quality diversity
([oscillation MAP-Elites](../2026-12-10_qd_oscillation_boardI/README.md)). Full story:
[journal 26 — pulse-count task](../../docs/history/26_PULSECOUNT_TASK.md). (The die-temperature column in these runs is
contaminated by FPGA activity: do not interpret it.)

## Files
| File | What |
|---|---|
| [`pulsecount_runs.png`](pulsecount_runs.png), [`make_figure.py`](make_figure.py) | the figure above and the script that draws it |
| `<run>/config.yaml` | the run's resolved configuration (backend written with its former name `tone`) |
| `<run>/summary.json` | final numbers, best genome, health result |
| `<run>/generations.jsonl` | statistics per generation |
| [`2026-12-09_pc-pilot/`](2026-12-09_pc-pilot/) | a 42-evaluation pilot that tested the pipeline (not a result) |
