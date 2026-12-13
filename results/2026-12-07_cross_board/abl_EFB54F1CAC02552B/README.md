# Cross-board knockouts: board B (EFB54F1CAC02552B)

One board of the [cross-board study](../README.md) (question, setup, figure and conclusion there): the evolved
oscillator and its knockouts measured digitally (edge rate, duty), 10 evaluations per block between blocks of the
original.

| File | What |
|---|---|
| `plan.json` | the measurement plan: every knockout (genome, class, what was changed) and the block order |
| `measurements.jsonl` | every single evaluation, in measurement order |
| `summary.csv` | one row per knockout: means of knockout and original, relative change, p- and q-values, verdict |
