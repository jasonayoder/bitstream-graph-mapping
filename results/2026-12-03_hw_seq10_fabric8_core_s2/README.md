# Falling-edge detector on hardware, seed 2 (2026-12-03)

**Question.** Seed 1 on hardware reached 0.837; in simulation 3 of 5 seeds reached 0.942 and 2 stayed at chance.
Is that spread a property of the task and algorithm, the same on hardware? This is the second hardware seed.

**Setup.** As [seed 1](../2026-12-03_hw_seq10_fabric8_core/README.md): board C, clocked-digital-stream firmware at
1 MHz (then called `stream`), `twoin` 8×8 core arm, microbial GA, 3 hours; seed **20261204**. Config: [`config.yaml`](config.yaml).

## Result
![Best and median training fitness and held-out fitness per generation (note the zoomed axis, 0.49 to 0.54): the best training score creeps up in small steps while the held-out score stays at chance](fitness.png)

| | |
|---|---|
| generations / evaluations | 411 / 5,922 in 3 h |
| best training fitness | 0.537 |
| held-out balanced accuracy | **0.490 — chance level** |

The small training gains (0.51 → 0.54) do not carry over to the held-out stimulus (0.49–0.52): they fit details of
the training stream, not the task — exactly what held-out validation is there to catch.

**Conclusion.** Like the two failing simulation seeds, this run never found the first step up from chance. Tally at
the same budget: hardware 1 of 2 seeds left chance, simulation 3 of 5 — the same "all or nothing" picture, too few
seeds to compare hardware with simulation. Seed 3 follows in
[`_s3`](../2026-12-03_hw_seq10_fabric8_core_s3/README.md). Full story:
[journal 20 — bgm hardware rollout](../../docs/history/20_BGM_HARDWARE_ROLLOUT.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml) | the resolved configuration |
| [`summary.json`](summary.json) | final numbers, best genome, health result |
| [`best.json`](best.json) | the best genome with its scores |
| [`fitness.png`](fitness.png) | the figure above |
| [`health.jsonl`](health.jsonl) | the board health check at the end of the run (passed) |
| [`meta.json`](meta.json) | bgm version, git commit, library versions, start time |
