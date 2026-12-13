# Cross-board knockouts: board F (800CE6BD9F87C6F5)

One board of the [cross-board study](../README.md) (question, setup, figure and conclusion there): the evolved
oscillator and its knockouts measured digitally (edge rate, duty), 10 evaluations per block between blocks of the
original.

| File | What |
|---|---|
| `plan.json` | the measurement plan: every knockout (genome, class, what was changed) and the block order |
| `measurements.jsonl` | every single evaluation, in measurement order |
| `summary.csv` | one row per knockout: means of knockout and original, relative change, p- and q-values, verdict |
