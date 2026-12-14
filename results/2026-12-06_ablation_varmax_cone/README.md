# Ablation of the evolved oscillator: the output's cone, first manual screen (2026-12-06)

**Question.** Before the automatic pipeline existed, a first screen asked: within the 8 nodes wired into the
oscillator's output (the "cone"), which knockouts change the oscillation measurably — even of the 6 nodes whose
logic cannot affect it?

**Setup.** Board I, the run-1 circuit of [input-free variance maximisation](../2026-12-05_hw_varmax_noinput_clockless/README.md),
31 knockouts of the cone (nodes to 0 and to 1, input connections cut) plus 3 shams, each measured 10× between blocks
of the original; 720 evaluations; same metrics and effect rule as the
[automatic pipeline](../2026-12-06_ablation_varmax_auto/README.md) (significant after false-discovery correction
**and** larger than every sham).

## Result
The pattern on the fabric (from the later automatic run of the same circuit, which confirmed it):

![Map of knockout effects on the 8×8 fabric, from the automatic pipeline](../2026-12-06_ablation_varmax_auto/figure.png)

| Class | Knockouts | With an effect |
|---|---|---|
| core (2 nodes) | 7 | 7 (six stop the oscillation; the logically ignored input cut: −8.3 % edge rate) |
| dead (6 nodes in the cone) | 21 | 9 |

Baseline: fitness 797 ± 19 ADC counts, edge rate 17,195 ± 51 per ms; largest sham change 0.26 % (edge rate).

**Conclusion.** Already this first screen showed that logically dead nodes wired to the core change the oscillator.
The full screen including the unconnected nodes is [`_all`](../2026-12-06_ablation_varmax_all/README.md); the
confirmed effects come from the [automatic pipeline](../2026-12-06_ablation_varmax_auto/README.md). Full story:
[journal 23 — ablation of the evolved VarMax circuit](../../docs/history/23_ABLATION_VARMAX.md).

## Files
| File | What |
|---|---|
| [`summary.md`](summary.md) | the screen's report: baseline, every knockout with change, p- and q-values, verdict |
| [`summary.csv`](summary.csv) | the same, one row per knockout |
| [`analysis.json`](analysis.json) | the full statistics (`bgm.analysis.ablation.analyze`) |
| [`plan.json`](plan.json), [`measurements.jsonl`](measurements.jsonl) | the measurement plan and every single evaluation |
