# QD libraries and DEAP integration — research (2026-12-01)

Question (user): which **stable, well-supported** platform gives us EAs + quality-diversity (QD) without
implementing algorithms from scratch, and how does it fit DEAP (already used, docs/14, docs/17)?
Release data below are from the PyPI JSON API (queried 2026-12-01); features from the official docs/changelogs.
Feeds docs/16 (modular system, Q8/Q9).

## Requirements from our setup
- **Bit-string genomes** (576–5,940 bits) with bit-flip mutation and crossover (not continuous vectors).
- **Ask/tell control**: we build, verify (S4) and evaluate bitstreams in batches on iCEFARM boards ourselves.
- **Noisy fitness** (tone task) → re-evaluation/averaging; deterministic for the digital tasks.
- Behaviour descriptors from our measurements; archive snapshots; resumable runs; CPU only (no GPU needed).
- Maintained, permissive or LGPL licence, Python 3.12 (`.venv312`).

## Candidates
| Library | Latest (date) | Cadence | Licence | Fit for us |
|---|---|---|---|---|
| **DEAP** | 1.4.4 (2026-04-17); 1.4.3 2025-05, 1.4.2 2025-01 | slow but alive | LGPL | EA toolbox + operators (bit-flip, one/two-point/uniform crossover, tournament/rank selection), algorithms (eaSimple, μ+λ); **no QD built in**. Already in use |
| **pyribs** (`ribs`) | 0.12.2 (2026-11-23); 0.12.0 2026-07, 0.11 2026-05, 0.10 2026-04 | **active**, regular | MIT | QD toolkit by the ICAROS lab (CMA-ME authors): archives Grid, CVT, SlidingBoundaries, Categorical, Proximity (novelty), DNS, Density, Discount; CMA-ME/MAE/MEGA via emitters; **ask/tell** scheduler; archives take any NumPy dtype (`solution_dtype`), `extra_fields` per elite, CMA-MAE soft thresholds (`learning_rate`, `threshold_min`); GeneticAlgorithmEmitter with a pluggable operator, **but only Gaussian/IsoLine operators ship — no bit-flip or crossover** (an `OperatorBase` exists for custom operators) |
| **qdpy** | 0.5.0 (2026-12-01) — 0.1.3 → 0.5.0 within ~1 week | burst after a 3-year pause | LGPL-3.0 (+BSD) | Very broad algorithm catalogue, optional **DEAP integration**, YAML experiments (`QDExperiment`), **DG-MAP-Elites for noisy evaluations**, run bundles/resume; but "Pre-Alpha", breaking changes in 0.1.3 (old results unreadable), near-daily releases → **not stable yet** (same original author, GitLab repo: a revival, not a takeover) |
| QDax | 0.5.0 (2025-05-27) | slowed | MIT | JAX/GPU, functional style, continuous/neuroevolution focus; awkward for external hardware evaluation and bit genomes |
| EvoTorch | 0.6.1 (2025-05-14) | slowed | Apache-2.0 | PyTorch/GPU, has MAP-Elites; continuous focus |
| pymoo / Nevergrad / evosax | 2026 / 2025 / 2026 | active | — | multi-objective / black-box / JAX-ES — not QD platforms |

## Recommendation
**DEAP + pyribs, bridged by a thin adapter (our only QD-specific code):**
- **pyribs** provides the QD machinery (archives, schedulers, CMA-MAE soft archives, novelty/DNS archives,
  ask/tell). Actively maintained, MIT, documented, published (JMLR-style paper, arXiv 2303.00191).
- **DEAP** provides the variation operators for bit strings (and keeps our existing GA runs unchanged).
- **Adapter** (~50–100 lines): a pyribs emitter (or `OperatorBase` operator) that draws parents from the
  archive and applies DEAP's `mutFlipBit` / `cxOnePoint`, storing genomes as `int8`/`bool` arrays; plus
  descriptor and noise handling in our evaluator (re-evaluate elites, keep k measurements in `extra_fields`).
- Our evaluation stays ours (iCEFARM batches, S4 verifier, health checks); both libraries are used through
  ask/tell, so the scheduler (docs/16) controls boards and timing.
- **Watch qdpy**: if it stabilises it offers DEAP integration, noise-aware DG-MAP-Elites and YAML experiments
  out of the box; re-evaluate in a few months.
Risks: pyribs is "Beta" (API changed across 0.x — pin the version); `OperatorBase`'s interface is not described
on the docs page (check the source before writing the adapter); no built-in noise handling.

## Proposed next step (needs the user's OK to install `ribs` from PyPI: https://pypi.org/project/ribs/,
docs https://docs.pyribs.org)
Offline proof of concept: pin `ribs==0.12.2` in `.venv312`; GridArchive over two descriptors with `int8`
genomes; custom bit-flip/crossover emitter using DEAP operators; run MAP-Elites with the delay-line Step()
model (sim backend) for a few hundred evaluations; check ask/tell batching, archive snapshots and resume.
Then, if good, a short MAP-Elites run on a free board.

## Connector design (implemented 2026-12-01: `tone/qd_connector.py`; user approved installing ribs==0.12.2)
- `DeapBitEmitter(EmitterBase)`: genomes are `int8` 0/1 arrays in a pyribs archive. `ask()`: empty archive →
  random (or given initial) genomes; otherwise parents sampled with `archive.sample_elites`, DEAP `cxOnePoint`
  / `cxTwoPoint` / `cxUniform` with probability `cxpb`, then DEAP `mutFlipBit` with an expected `flips` bit flips
  per genome. DEAP operators use Python's global `random`; the emitter keeps its **own** random state and swaps it
  in/out around every call (reproducible, resumable, isolated from other code). Explicit 0/1 bounds (pyribs' default
  ±inf bounds are invalid for integer dtypes).
- `QDRun`: scheduler ask/tell loop around a user evaluator `evaluate(genomes) -> (objective, measures, fields)`;
  optional averaging over `repeats` evaluations per genome (noisy tasks); checkpoint = pickle of the scheduler
  (archive + emitters, incl. their RNG states) + run counters; archive snapshots as records.
- Evaluation stays outside (iCEFARM batches + S4 verifier); the connector never touches hardware.

## Test plan (implemented in `tests/test_qd_connector.py` + `tone/qd_fabric_check.py`)
| ID | What | Pass criterion |
|---|---|---|
| T1 | environment | ribs 0.12.2, deap ≥ 1.4.4, numpy shared; pyribs GridArchive accepts `int8` solutions |
| T2 | mutation statistics | mean flips per genome ≈ `flips` (within 4 standard errors over 2,000 children); variance ≈ binomial |
| T3 | crossover correctness | every child position comes from one of its two parents; one-point children = prefix of one parent + suffix of the other; `cxpb=0` → children differ from a parent only by mutation |
| T4 | dtype/shape/values | `ask()` returns `(batch, n)` `int8` with only 0/1; never NaN; matches `batch_size` |
| T5 | no aliasing | archive elites are unchanged after `ask()` (operators work on copies) |
| T6 | empty-archive start | first `ask()` returns `batch_size` random genomes (or the given initial genomes exactly) |
| T7 | archive round trip | genomes inserted via the scheduler are stored bit-exactly; better objective replaces, worse does not; new cell added; `extra_fields` stored |
| T8 | determinism | same seeds → identical archive after N iterations; different seed → different archive; other users of global `random` do not change results |
| T9 | checkpoint/resume | run N + pickle + reload + M iterations == uninterrupted N+M run (identical archive) |
| T10 | QD effectiveness (analytic toy) | bit-string task with known optimum per cell (descriptors = density of ones in two halves, objective = alternation score): MAP-Elites reaches ≥ 90 % coverage and beats random search on QD score at equal evaluations |
| T11 | noise handling | noisy objective: elite objective inflation (stored − true) shrinks with `repeats` (k = 1 vs 4) |
| T12 | DEAP GA unaffected | existing `evolve.py` GA helpers still import and run (no global-state interference) |
| F1 | fabric integration (sim) | MAP-Elites on the delay-line Step() model: descriptors (fraction of registered nodes, output toggle rate) computed, archive fills, every elite builds into a bitstream that passes S4, best elite's sim score reproduces |
| H1 | hardware smoke (needs go-ahead) | ~200 evaluations on a free board through ask/tell batches: no anomalies, archive fills, health check passes |

## Test results (2026-12-01)
- `tests/test_qd_connector.py` (pytest): **20 passed** (T1–T12; T2 ×3 mutation rates, T3 ×3 crossovers + prefix/suffix +
  no-crossover, T10 ×3 seeds). Highlights: flip rate matches binomial expectation (mean and variance); one-point
  children are always prefix/suffix of their parents; archive elites never altered by `ask()`; same seeds → identical
  archive even with other code consuming global `random`, and the connector leaves the global state untouched;
  checkpoint + resume == uninterrupted run; MAP-Elites on the analytic toy: coverage 0.975–0.988 vs random search
  0.62–0.69 at equal evaluations, QD score 1.4–1.5× random; repeats = 4 cut noise-induced elite inflation.
- T10 criterion history: first guess "QD ≥ 1.5× random at 7,040 evaluations" gave 1.47×; seed 31 also showed slower
  coverage (0.77/0.82/0.98/0.99 at 100/220/400/700 iterations, last empty cells = extreme corners, no stall) → now
  3 seeds, 12,800 evaluations, coverage ≥ 0.90, ≥ random + 0.2, QD ≥ 1.25× random.
- `tone/qd_fabric_check.py` (F1, sim backend): **PASS** — descriptors in range; the seeded reference delay line is stored
  with objective 1.0; all elites re-simulate to identical objective/measures and build into bitstreams that pass S4;
  checkpoint/resume with the real evaluator identical to an uninterrupted run.
- Observations: in batch mode pyribs reports NEW for every solution of a batch that lands in a previously empty
  cell (even several in one cell), so emitter "new" counts can exceed the elite count. Pyribs pulled in pandas,
  scipy, scikit-learn and numba (numpy unchanged at 2.5.5).
- **H1 hardware smoke PASS** (2026-12-02, board C 0DD72323B12CBB01, user go-ahead, `tone/qd_hw_smoke.py 10 20`, health checks
  before/after PASS): 200 evaluations in 10 ask/tell batches, no anomaly (one reservation retry), 13 elites (coverage 0.20 of
  an 8×8 grid), reference delay line stored with 1.0, **all 13 elites' hardware outputs == Step() model bit for bit**;
  ~43 s per batch of 20 (build + S4 + board). Checkpoint per iteration in `build/qd_smoke/`.
