# Falling-edge detector on hardware, seed 3 (2026-12-03)

**Question.** Seed 20261205 reached 0.942 in simulation. Does the same seed succeed on the real chip too?

**Setup.** As [seed 1](../2026-12-03_hw_seq10_fabric8_core/README.md) (board C, clocked-digital-stream firmware at
1 MHz, then called `stream`; `twoin` 8×8 core arm; microbial GA), seed **20261205**, with a longer budget of
5.5 hours. Config: [`config.yaml`](config.yaml).

## Result
![Best and median training fitness per generation: a climb to about 0.95 by generation 50, then a flat plateau to the end](fitness.png)

| | |
|---|---|
| generations / evaluations | 750 / 10,810 in 5.5 h |
| best training fitness | 0.946 |
| held-out balanced accuracy | **0.942 from generation 50 on — not solved** (needs 0.95) |

**Conclusion.** The seed that succeeds in simulation also succeeds on hardware, reaching exactly the same held-out
value (0.942). Over all runs: hardware seeds 0.837 / 0.490 / 0.942, simulation seeds 0.942 / 0.498 / 0.942 / 0.500 /
0.942 — on both, a run either reaches a ~0.94 plateau or stays at chance, and none reached 0.95 within this budget.
Full story: [journal 20 — bgm hardware rollout](../../docs/history/20_BGM_HARDWARE_ROLLOUT.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml) | the resolved configuration |
| [`summary.json`](summary.json) | final numbers, best genome, health result |
| [`best.json`](best.json) | the best genome with its scores |
| [`fitness.png`](fitness.png) | the figure above |
| [`health.jsonl`](health.jsonl) | the board health check at the end of the run (passed) |
| [`meta.json`](meta.json) | bgm version, git commit, library versions, start time |
