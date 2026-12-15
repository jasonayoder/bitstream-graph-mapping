# Do "irrelevant" parts of an evolved oscillator matter? Ablation, automatic pipeline (2026-12-06)

**Question.** In Thompson's famous experiment, cells that were not even connected to the output still mattered. Does
our evolved oscillator (input-free variance maximisation, [run 1](../2026-12-05_hw_varmax_noinput_clockless/README.md))
behave the same way? By its logic only 2 of its nodes matter. We knock out every component one at a time on the real
chip and measure whether the oscillation changes.

**Setup.** Board I, timed-analog-measurement firmware (then tone2), the run-1 circuit (clockless, no input).
[`tools/studies/ablation.py`](../../tools/studies/ablation.py) with the module `bgm.analysis.ablation` — a rule-based pipeline, no human judgement in the
loop: **screen** (every knockout in the output's cone measured 10× between blocks of the original; the 56 nodes
with no wire to the output knocked out as groups, bisected if a group shows an effect) → **confirm** (the flagged
knockouts and negative controls measured 100× per block). Knockouts: a node forced to constant 0 or 1 with its inputs
disconnected, or one input connection cut (rewired to 0). Each knockout bitstream differs from the original only in
that node's tile and passed the safety checks. **Sham knockouts** (the original re-uploaded) show how much the
measurement drifts by itself. Metrics: the ADC variance (the fitness) and the digital edge rate of the output
(≈ 17,100 edges per ms, the most sensitive measure, noise 0.3 %).

## Result
![Map of the 8×8 fabric, knockouts to 0 (left) and to 1 (right): the two core nodes at (6,0) and (7,0) stop the oscillation; node (6,1) changes the edge rate by about −8 to −12 %, node (5,1) to 1 by −10 %, node (5,0) by about −1 %; the 56 unconnected nodes show nothing](figure.png)

| Class (from the genome alone) | Knockouts | Confirmed effect |
|---|---|---|
| **core** — the 2-node ring oscillator | 7 | 7: six stop the oscillation; cutting the input that the output node's logic **ignores** changes the edge rate by −8 % |
| **dead** — 6 nodes wired into the output's cone but without logical effect | 21 | large (−8 to −12 %): node (6,1) to 0 and to 1, its input from the core cut, node (5,1) to 1; small (−0.7 to −1 %): node (5,0) at both levels and its input cut |
| **unconnected** — 56 nodes with no wire to the output | 2 group tests (+ bisection) | none established (all 56 forced to 0 together: −0.4 %, the size of the drift) |

The largest sham change was 0.19–0.3 % of the edge rate; an effect counts only if it is statistically significant
(false-discovery corrected) **and** larger than every sham, because the oscillator drifts slowly.

**Conclusion.** Logic says 2 nodes matter; the chip says at least 4 more components change the oscillator by 8–12 %
and another group by about 1 %. All of them are **wired to the core** — they read its output or drive the input the
core ignores — so the likely mechanisms are electrical (a toggling vs. static ignored input changes the look-up
table's delay; an extra reader loads the core's output wire). Parts with no wire to the oscillator showed nothing
reliable. The digital control ([seq-detect 1101 ablation](../2026-12-06_ablation_seq1101_auto/README.md)) shows
the opposite: there, only the logical core matters. Replications on more boards followed in journals [24](../../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) and [25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md). Full
story: [journal 23 — ablation of the evolved VarMax circuit](../../docs/history/23_ABLATION_VARMAX.md).

**Later (2026-12-15):** what each node of this circuit carries, and how much the wire that reads it changes the circuit: [node probe](../2026-12-15_node_probe_varmax/README.md) (journal 32).

## Files
| File | What |
|---|---|
| [`report.md`](report.md) | the pipeline's complete report: baseline, every knockout with p-values, group bisection, confirmation verdicts |
| [`figure.png`](figure.png) | the fabric map above |
| [`confirm_selection.json`](confirm_selection.json) | which knockouts the screen flagged for confirmation, and the negative controls |
| [`screen/`](screen/), [`confirm/`](confirm/) | the two stages: `plan.json` (what was measured, in which order), `measurements.jsonl` (every evaluation), `summary.csv` (one row per knockout) |
