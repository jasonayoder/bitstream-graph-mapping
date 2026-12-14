# First bgm result: a sequence detector evolved in simulation (2026-12-02)

**Question.** Can the new bgm package evolve a non-trivial clocked circuit end to end — genome, fabric layout,
simulator, algorithm, held-out validation? The task: output 1 exactly in the cycle after the input has shown the
bit sequence 1, 1, 0, 1 (`seq-detect`, pattern `1101`), which needs memory of the last four input bits.

**Setup.** Simulation only (`sim` backend: the cycle model, no boards). Mode `twoin` with the standard 8×8 fabric
(`fabric8`), node inputs from {N, S, E, W, own output, constant 0} and the 8-bit output-pin gene — the "core arm" of
the digital task suite. Microbial GA (population 32), seed 20263101, budget 40,000 evaluations, stopping when solved
(held-out balanced accuracy ≥ 0.95). Config: [`config.yaml`](config.yaml). Runtime about 3 minutes.

## Result
![Best and median training fitness and held-out fitness per generation: long plateaus near 0.55 and 0.88, then a final jump to 0.97](fitness.png)

| | |
|---|---|
| generations / evaluations | 1,700 / 24,372 |
| best training fitness | 0.976 |
| held-out balanced accuracy | **0.974 — solved** |

The search spends long stretches on plateaus (around 0.55, then 0.88) and improves in sudden jumps, typical of
digital tasks where a few connections must all be right at once.

**Conclusion.** The whole bgm pipeline works: the first circuit it evolved solves its task on a stimulus it never
saw. The same genome was later loaded onto a real board: it scored **0.974 on hardware, bit for bit the same output
as the model** (hardware stage H7 — every model-verified circuit on a board; [journal 20](../../docs/history/20_BGM_HARDWARE_ROLLOUT.md)). One seed only — the
seq-detect comparisons across seeds are in the 2026-12-03 folders. Full story:
[journal 20 — bgm hardware rollout](../../docs/history/20_BGM_HARDWARE_ROLLOUT.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml) | the resolved configuration of the run |
| [`summary.json`](summary.json) | final numbers (generations, evaluations, best training and held-out fitness, solved, best genome) |
| [`best.json`](best.json) | the best genome (hex) with its training and held-out scores |
| [`fitness.png`](fitness.png) | the figure above (`bgm report --plot`) |
| [`meta.json`](meta.json) | bgm version, git commit, library versions, start time |
