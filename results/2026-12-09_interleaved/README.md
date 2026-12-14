# Interleaved replications: a drift-proof test of single knockouts (2026-12-09)

**Question.** The [replicate oscillator](../2026-12-08_hw_varmax_rep2/README.md) drifts so strongly (0.3–9 MHz between
evaluations) that the usual block design cannot tell a small knockout effect from drift. Do the effects of the
unconnected nodes (4,4) and (5,6) survive a design in which drift cancels out?

**Setup.** [`tools/studies/interleaved.py`](../../tools/studies/interleaved.py): in each of 150 rounds every condition — the original **twice**, the
knockouts, a negative control (6,6), the core knockout — is measured once, in random order. Each knockout is compared
with the two originals of the same round (geometric-mean ratio, paired sign-flip permutation test); the two originals
against each other are the null. Runs: board I (first, 9 conditions; then a second session with the pair knockouts),
board G (B6E5) and board C (0DD7), the last two digital readout only.

## Result
The figures are in [`2026-12-09_rep2_ablation_maps`](../2026-12-09_rep2_ablation_maps/README.md) (first run) and
[`2026-12-10_rep2_pair_maps`](../2026-12-10_rep2_pair_maps/README.md) (pairs, three boards):

![Fabric map of the first interleaved run on board I](../2026-12-09_rep2_ablation_maps/fabric.png)

| Run | Folder | Key result (edge rate) |
|---|---|---|
| board I, first session | [`interleaved_rep2_boardI/`](interleaved_rep2_boardI/) | (4,4) +67 %, (5,6) +52–54 %, control (6,6) +1/−2 % (n.s.) |
| board I, pairs | [`interleaved2_boardI/`](interleaved2_boardI/) | (4,4) +25 %, (5,6) +17 %, both +33 % |
| board G | [`interleaved2_B6E5/`](interleaved2_B6E5/) | (4,4) −37 %, (5,6) −36 %, both −80 % |
| board C | [`interleaved2_0DD7/`](interleaved2_0DD7/) | (4,4) −0.3 %, (5,6) −2.6 %, both −2.9 % |

In every run the null (original vs original) was within a few percent and its confidence interval included 0.

**Conclusion.** The design works: effects far smaller than the drift become measurable, and the negative control
stays at zero. The unconnected nodes' effect is real on all three boards, with board-specific sign and size. Full
story: [journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md).

## Files
| Folder | What |
|---|---|
| `<run>/report.md` | the run's report: null, every condition's effect with confidence interval and p-value, per metric |
| `<run>/analysis.json` | the same numbers, machine-readable |
| `<run>/plan.json` | the conditions, number of rounds, random seed, readout |
