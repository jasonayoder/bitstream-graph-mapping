# Task suite

The tasks of the GECCO 2027 comparison: what each one asks for, how it is scored, and enough detail to rebuild it. The suite was fixed on 2026-11-27 ([`GECCO_EXPERIMENT_PLAN.md`](GECCO_EXPERIMENT_PLAN.md) §2). This file was checked against `src/Tasks.h` and `src/Tasks.cpp` on 2026-12-01. The code is the final word: every constant below is named there.

Tasks that were tried and are no longer part of the suite are listed in [§5](#5-tasks-no-longer-in-the-suite).

## 1. The suite at a glance

Five tasks, 11 settings, each run on 8×8 and 14×14 grids of 2-input LUT tiles: **22 cells**. Every task has one input pin and one output pin.

| Function | Task (`--task`) | Settings (`--param`) | Output must be |
|---|---|---|---|
| memory | `delay-line` | d = 8 | the input d cycles ago |
| edge detection | `seq-detect` | 10 | high on each falling edge (last two inputs 1, 0) |
| pattern recognition | `seq-detect` | 101, 1101, 11010 | high when the last L inputs equal the pattern |
| counting | `pulse-counter` | k = 1, 2, 3 | bit k of the number of 1s seen since reset |
| filtering | `debounce` | m = 2, 3 | the input, once it has held a value for m cycles |
| frequency | `tone-discrim` | 8 | high for a square wave of period 8, low for periods 2, 4, 16 |

**Arms.** The far-corner arm (W3) runs six of the settings (delay line 8, edge detector, seq-detect 1101, pulse counter 2, debouncer 2, tone discrimination) with the output fixed at the far corner. The 4-input LUT arm (W4) runs those six plus debouncer 3 at 8×8. The tasks themselves are the same in every arm.

**Solved** means held-out balanced accuracy ≥ 0.95 (`held_out.balanced_accuracy` in `validation_metrics.json`).

## 2. Common protocol

**Fabric.** The fabric is defined by the contract in the [top-level README](../README.md#fabric-contract), in brief:
- a grid of tiles;
- each tile is a LUT whose inputs select N, E, S, W, its own output, or 0, with an optional register;
- `Step()` is one rising edge: settle, register every next Q from the same snapshot, settle again.

**Pins.**
- **Input:** always tile (0, 0). The input tile's output is clamped to the driven bit, so it acts as a signal source.
- **Output (core and 4-input arm):** placed by the 8-bit pin gene (`<encoding>:pin`).
  - Two 4-bit Gray-coded fields give a row value and a column value v ∈ 0…15.
  - Each is mapped to the grid as ⌊v·n/16⌋.
  - A pin that lands on the input tile moves to the next tile in row-major order.
- **Output (far-corner arm):** fixed at (rows−1, cols−1), with no pin gene.

**Timing.**
- The input bit for cycle t is applied before edge t, and the output is read after edge t.
- So a register that samples the input directly already holds x(t) when it is read.
- An output equal to x(t−d) therefore needs d + 1 register stages on its path.

**Episodes.**
- An episode is one input stream, a target bit per cycle, and a mask saying which cycles are scored.
- Before each episode the task sets every registered tile's Q: either from a start-state vector (row-major, one bit per tile) or to zero. Any initial state stored in the genome is overwritten.

**Start states.**
- Training streams draw their start state from a panel of two random states shared by every stream of the run. A start state therefore cannot identify an episode; pilots showed that per-episode random states let evolution memorize episodes ([§5](#5-tasks-no-longer-in-the-suite), tone).
- Held-out streams each get their own random start state.
- The pulse counter is the exception: it always starts from zero.

**Score.**
- Balanced accuracy at the output pin over all scored samples, pooled across episodes: ½(TPR + TNR).
- A class with no samples counts as 0.5, so any output that ignores the input scores 0.5.
- The pulse counter and tone discrimination select on variants of this, described with each task. Held-out scoring is pooled balanced accuracy for every task.

**Held-out validation.**
- After the run, the best genome is scored on episodes never used in selection: new streams, and new start states, from a fixed seed.
- Results are written to `validation_metrics.json` (training and held-out counts, rates and balanced accuracy) and `validation_behavior.csv` (every held-out sample).

**Random numbers.**
- Every stream and start state comes from `RandomState` in `src/random.cpp`, the Numerical Recipes `ran1` generator (Park–Miller with a Bays–Durham shuffle).
- A Bernoulli(p) bit is `UniformRandom(0,1) ≤ p`.
- Training corpora are seeded with the **run seed** plus a fixed offset. Runs with the same seed therefore see the same training streams whatever the encoding, and runs with different seeds see different ones. Held-out corpora use a fixed seed.
- The order of draws is in each task's constructor in `src/Tasks.cpp`. Reproducing the exact streams needs that order; reproducing the protocol does not.

| Task | Training seed | Held-out seed | Training / held-out episodes | Cycles per episode |
|---|---|---|---|---|
| `delay-line` | run seed + 104723 | 2026111503 | 16 / 64 | 128 |
| `seq-detect` | run seed + 104743 | 2026111804 | 32 / 64 | 128 |
| `pulse-counter` | run seed + 130363 | 2026111504 | 16 / 64 | 128 |
| `debounce` | run seed + 104759 | 2026112701 | 16 / 64 | 128 |
| `tone-discrim` | run seed + 7919 (start-state panel) | 2026111502 | 60 / 64 | 96 |

**Running one cell** (the setup of step 3, [`../exps/2026-11-27_step3/run.py`](../exps/2026-11-27_step3/run.py)):

```bash
make evolve_fabric
bin/evolve_fabric --task seq-detect --param 1101 --encoding cppn:pin --rows 14 --cols 14 --lut-inputs 2 --mut 0.004 --pin-mut 0.01 --alg microbial --pop 32 --topology ring --radius 2 --infection 0.5 --full-generations --evals 128000 --seed 20263101 --prefix out/
```

The search settings and per-encoding mutation rates are in [`GECCO_EXPERIMENT_PLAN.md`](GECCO_EXPERIMENT_PLAN.md); the encodings are in [`ENCODINGS.md`](ENCODINGS.md); every option and output file is in [`USAGE.md`](USAGE.md).

## 3. Tasks

### Delay line (`delay-line`, d = 0…32; suite: d = 8)
- **Target:** y(t) = x(t − d). Cycles t < d are not scored.
- **Input:** a symmetric Markov stream. The first bit is Bernoulli(0.5); after that the value switches with probability 0.25 per cycle. Long runs mean an output that is k cycles off still matches about 0.5 + 0.5·0.5^k of the samples, which gives partial credit.
- **Start state:** the shared two-state panel in training (streams alternate between the two states), and a random state per stream when held out.
- **Fitness:** balanced accuracy.

### Sequence detector (`seq-detect`, pattern P; suite: 10, 101, 1101, 11010)
- **Pattern:** P is written in binary digits starting with 1, of length L = 2…8. For example, 10 is the falling-edge detector.
- **Target:** y(t) = 1 exactly when (x(t−L+1), …, x(t)) = P. Overlapping matches count.
- **Scored cycles:** t ≥ L − 1.
- **Input:** Bernoulli(0.5) bits.
- **Start state:** as for the delay line.
- **Fitness:** balanced accuracy.

### Pulse counter (`pulse-counter`, k = 0…5; suite: k = 1, 2, 3)
- **Target:** y(t) = ⌊c(t)/2^k⌋ mod 2, where c(t) = Σ_{s≤t} x(s) counts the 1s since reset, including the current cycle. The output toggles once every 2^k pulses.
- **Input:** Bernoulli(0.5) bits.
- **Start state:** all registers at zero in both splits, because the count is defined from reset.
- **Scored cycles:** every cycle.
- **Fitness (joint scoring):**

  F = ½ · BA(output pin, q_k) + ½ · (1/(k+1)) · Σ_{j=0..k} max over all tiles of BA(tile, q_j)

  Here q_j is bit j of the count and BA is balanced accuracy over the training samples. Scoring the output pin against q_k alone gives no credit for a partial counter: the next-lower bit, the input and a delayed input all score exactly 0.5. The joint score credits each correct stage wherever it is built ([`../exps/2026-11-09_counter_joint`](../exps/2026-11-09_counter_joint)).
- **Held-out:** the output pin only, against q_k.

### Debouncer (`debounce`, m = 2…8; suite: m = 2, 3)
- **Target:** the output takes the input's value once the input has held that value for m consecutive cycles, the current cycle included. Otherwise it keeps its previous value, so a glitch shorter than m cycles never reaches the output.
- **Scored cycles:** from the first cycle at which m equal inputs have been seen in a row. Before that, the output depends on the unknown start state.
- **Input:** a slow level with inverted glitches. The level starts Bernoulli(0.5). On each later cycle with no glitch in progress:
  - the level flips with probability 0.08;
  - otherwise, a glitch starts with probability 0.15. Its length is uniform on 1…m−1 cycles, beginning this cycle.
- **Start state:** as for the delay line.
- **Fitness:** balanced accuracy.
- **Note:** simple circuits get high partial credit. Copying the input one cycle late scores about 0.90 at m = 2 ([`../exps/2026-11-27_step1`](../exps/2026-11-27_step1/README.md)). Report solve counts, not mean scores.

### Tone discrimination (`tone-discrim`, target period 2, 4, 8 or 16; suite: 8)
- **Input:** a square wave with period T ∈ {2, 4, 8, 16} and phase φ: x(t) = ⌊(t + φ)/(T/2)⌋ mod 2.
- **Target:** high throughout if T is the target period, otherwise low.
- **Presentations:** each lasts 96 cycles. Cycles 0–31 are an unscored warm-up and cycles 32–95 are scored.
- **Training:** every phase of every period (2 + 4 + 8 + 16 = 30 waveforms), each from both states of the shared panel, for 60 presentations. The same two start states appear under every class.
- **Held-out:** 16 presentations per period. Presentation i uses phase i mod T and its own random start state.
- **Fitness:** ½ · (mean output for the target period) + ½ · (1 − mean over the three distractor periods of their mean output). Each period's mean is taken over its own presentations.

  Every period therefore carries equal weight. The pooled training balanced accuracy in `validation_metrics.json` gives longer periods more weight, because they have more presentations, so it can differ from the selection fitness. On the held-out set every period has 16 presentations, and the two measures agree.

## 4. Reference circuits

Hand-built circuits in `src/test_tasks.cpp` show that a setting is solvable on the fabric. Each scores 1.0 on training and held-out under the scorer above.

| Setting | Reference | Test |
|---|---|---|
| delay line 8 | path along row 0 and the last column, first d + 1 tiles registered; 8×8 and 14×14 | `TestLadderReferencesAcrossGrids` |
| pulse counter k | synchronous counter, one registered XOR stage per bit, needs 2k + 3 columns: k ≤ 2 at 8×8, k ≤ 3 at 14×14 | `TestLadderReferencesAcrossGrids` |
| debouncer m = 2, 3 (and 4) | 8×8 and 14×14; the circuit for m does not solve m + 1 | `TestDebounceReference` |
| seq-detect 101 | shift register plus two AND tiles; 10×10 | `TestSuiteV2Tasks` |

There is no reference circuit under this scorer for the edge detector (10), seq-detect 1101 or 11010, pulse counter 3 at 8×8, or tone discrimination. For these, solvability rests on evolved runs. Pulse counter 3 at 8×8 is only not covered by this layout; it is not shown to be impossible.

## 5. Tasks no longer in the suite

The code still accepts all of these names, so earlier runs reproduce, but none is part of the comparison. Their full specifications are in the comments of `src/Tasks.h` and in the previous version of this file (`git show d8a941356:docs/BENCHMARKS.md`).

### Tested and dropped

| Task (`--task`) | What it was | Why it was dropped | Where tested |
|---|---|---|---|
| `activity` | maximize every tile's switching rate | trivial: a uniform fabric of registered inverters scores 1.0 | [`2026-11-07_sweep1`](../exps/2026-11-07_sweep1) |
| `tone-discrim-fixedphase` | tone at phase 0, from reset | memorized: the pilot circuit scoring 1.0 fell to 0.56 held-out | [`2026-11-08_suite_pilot`](../exps/2026-11-08_suite_pilot) |
| tone with per-presentation random start states (no task name; intermediate revision) | — | memorized (training 0.75–1.0, held-out 0.29–0.52); led to the shared-panel rule | same |
| `pulse-counter-pinonly` | pulse counter scored at the pin only | no credit for partial counters; replaced by joint scoring on 2026-11-09 | [`2026-11-09_counter_joint`](../exps/2026-11-09_counter_joint) |
| `seq-1101` | 1101 detector scored by per-stream F1 | duplicates `seq-detect 1101`, which is scored like the other tasks | D2 comparison |
| `target-cycle` | whole-grid state recurs with period T (autonomous) | no input; set aside for input–output tasks | D2 comparison |
| `pin-oscillator` | square wave of period T at a pin (autonomous) | no input | D2 comparison |
| `pattern-match` | every tile holds a fixed bit, checkerboard with p % flipped (autonomous) | no input (it was the irregularity control) | D2 comparison, E1–E7 |
| `phase-pattern` | every tile follows a square wave at a set phase, p % of tiles off the checkerboard phase (autonomous) | no input | D2 comparison (period 4), [`2026-11-21_floor_redesign`](../exps/2026-11-21_floor_redesign/README.md) |
| `serial-adder` | bit-serial adder, two input pins | no variant solved in 125 runs; needs two inputs | same |
| `tone-route` | structural score: distance between the input's and output's functional cones | a warm-up stage for staged runs, not a task; the suite runs every task cold | [`2026-11-08_budget_staging`](../exps/2026-11-08_budget_staging) |

### Dropped settings of tasks still in the suite

| Setting | Why |
|---|---|
| delay line d = 2, 4, 6 | earlier ladder rungs; d = 4 was at the ceiling. d = 8 is kept as an easy anchor (also at the ceiling in the step-1 pilot) |
| debouncer m = 4 | piloted in step 1 (0 of 20 solved); m = 2 and 3 were kept |
| pulse counter k = 0 | in the earlier comparison; not carried into the GECCO suite |
| the earlier grids (6×6, 10×10) | the suite uses 8×8 and 14×14 |

### Difficulty ladders across grid sizes

The earlier 19-setting comparison (D2, E1–E7) ran each task at several settings on 6×6, 8×8, 10×10 and 14×14, with the output fixed at the far corner and, for the input-driven tasks, also at (5,5). Its results are in [`RESULTS_REPORT.md`](RESULTS_REPORT.md) and [`SYNTHESIS.md`](SYNTHESIS.md). The reference-circuit coverage of those rungs is the `TestLadderReferencesAcrossGrids` test above.

### Considered, never implemented

Multi-pin tasks were considered and left as future work, because the pin gene extends directly to several pins:
- shift register;
- majority voter;
- quadrature decoder;
- ripple adder.

No code or runs exist for them.
