# Ablation confirm stage

The second stage: the knockouts flagged by the screen, plus negative controls, measured many more times per block. Question, setup and results: [the study's README](../README.md) and `../report.md`.

| File | What |
|---|---|
| `plan.json` | the measurement plan: every knockout (genome, class, what was changed) and the block order |
| `measurements.jsonl` | every single evaluation, in measurement order (knockout id, block, metrics) |
| `summary.csv` | one row per knockout: mean of the knockout and of the original blocks around it, change, p-value |
