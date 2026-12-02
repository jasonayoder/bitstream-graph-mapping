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
