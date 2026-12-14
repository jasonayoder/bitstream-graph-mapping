# Ablation of the evolved oscillator: every component individually (2026-12-06)

**Question.** Do even the 56 nodes with **no wire at all** to the oscillator matter, as in Thompson's experiment?
This screen knocked out every component of the 8×8 fabric individually — 199 knockouts.

**Setup.** Board I, the run-1 circuit of [input-free variance maximisation](../2026-12-05_hw_varmax_noinput_clockless/README.md);
199 knockouts (cone and unconnected nodes, both levels, connections) and 20 shams, each measured 10× between blocks
of the original; 4,080 evaluations (about 25 minutes for the unconnected nodes alone). Same metrics and effect rule as
the [automatic pipeline](../2026-12-06_ablation_varmax_auto/README.md).

## Result
![Map of knockout effects on the 8×8 fabric, from the automatic pipeline (same circuit)](../2026-12-06_ablation_varmax_auto/figure.png)

| Class | Knockouts | With an effect |
|---|---|---|
| core (2 nodes) | 7 | 7 |
| dead (6 nodes in the cone) | 21 | 8 |
| unconnected (56 nodes) | 151 | 1, marginal (0.35 % against a sham floor of 0.30 %) |

With 20 shams, significance alone flagged 5 of them (the oscillator drifts slowly) — which is why an effect must also
exceed the largest sham change.

**Conclusion.** Unconnected nodes show no reliable effect one by one. The automatic pipeline later reached the same
conclusion with two **group** knockouts (all 56 at once) in 2 minutes instead of 25 — with the caveat that opposite
effects of single nodes could cancel in a group. Full story:
[journal 23 — ablation of the evolved VarMax circuit](../../docs/history/23_ABLATION_VARMAX.md).

## Files
| File | What |
|---|---|
| [`summary.md`](summary.md) | the screen's report: baseline, every knockout with change, p- and q-values, verdict |
| [`summary.csv`](summary.csv) | the same, one row per knockout |
| [`analysis.json`](analysis.json) | the full statistics |
| [`plan.json`](plan.json), [`measurements.jsonl`](measurements.jsonl) | the measurement plan and every single evaluation |
