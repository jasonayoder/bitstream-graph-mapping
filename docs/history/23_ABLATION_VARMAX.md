# 23 Ablation of the evolved VarMax circuit (2026-12-06)

Question (user): do components that should not matter in principle measurably change the output, as in Thompson's
experiment? Tool: `tools/ablation.py` (no AI agent involved; rules and thresholds on the command line), module
`bgm.analysis.ablation`. Circuit: the input-free, clockless oscillator of [22](22_VARMAX_INPUT_FREE.md) on board I.

## Protocol
Baseline (100 evaluations of the original) → per knockout: k evaluations of the knockout, then k of the original again;
the knockout is compared with the original blocks before and after it (permutation test, false-discovery correction);
sham knockouts (the original re-uploaded) give the empirical null. **Effect = significant AND larger than the largest
sham change of the stage** — needed because the oscillator's frequency drifts slowly (significance alone flagged 5 of
20 shams). Knockouts: node → constant 0 / 1 with inputs disconnected; connection → input rewired to constant 0. Every
knockout bitstream differs from the original only in that node's tile and passes S3 + S4. Metrics per evaluation:
ADC1 variance (the fitness), ADC1 mean, and the digital edge rate of pin 27 (≈ 17,100 edges/ms; the most sensitive).

## Results
Noise: fitness sd 19 counts (2.4 %); edge rate sd 0.3 %. Largest sham change: 0.30 % (edge rate).

| Class (from the genome) | Individual knockouts | With an effect | Sizes (edge rate) |
|---|---|---|---|
| core (2 nodes: the ring oscillator) | 7 | 7 | 6 stop the oscillation; cutting the logically ignored B input of (6,0): −8 % |
| dead (6 nodes wired into the cone, no logical effect) | 21 | 8 (screen), see confirmation | 4 at −8 … −11.8 %; 4 at −0.7 … −1.0 % |
| unconnected (56 nodes, no wire to the output) | 151 | 1 marginal (0.35 % vs floor 0.30 %) | — |

**Confirmation (100 evaluations per block), automatic pipeline:** CONFIRMED with large effects — node (6,1) → 0
(−11.8 % edge rate, −9.3 % fitness), node (6,1) → 1 (−8.2 %), its input from the core cut (−11.8 %), node (5,1) → 1
(−10.3 %). CONFIRMED small (−0.7 … −0.8 %): node (5,0) at both levels, its input cut, input B of (6,1) cut. Effects
below ≈ 0.5 % (a few dead-node knockouts, and the 56 unconnected nodes forced to 0 as a group: −0.4 %) are of the size
of the drift within the stage (0.36 %) and of the sham floor (0.27 %, 4 shams): **not established**.

![Ablation heat-map](../figures/ablation_varmax.png)

## Reading
- Logic says only 2 nodes matter. Hardware says at least 4 more components change the oscillator by 8–12 %, and a
  second group by ≈ 1 %: all are **wired to the core** (they read its output, or drive the input the core ignores).
- Candidate mechanisms (hypotheses): node (6,1) copies the core's output back into (6,0)'s ignored LUT input — a
  toggling vs. static ignored input changes the LUT's delay; a reader loads the core's output wire (track multiplexer
  on or off); the level (0 vs 1) matters (−11.8 % vs −8.2 %).
- Components with no wire to the oscillator show nothing reliable individually; as a group at most a few tenths of a
  percent.
- **Group shortcut:** the two group tests of the 56 unconnected nodes took 2 minutes instead of 25 for 151 individual
  ones and reached the same conclusion (no large effect), with the caveat about cancelling effects.
- Digital control (evolved seq-detect 1101, clocked, board C): 32/32 core knockouts change the output, the 54
  unconnected nodes change no output bit — physics matters where timing is the behaviour.

## Data
`results/2026-12-06_ablation_varmax_cone`, `_all` (individual screen), `_auto` (pipeline: report.md, figure, every
evaluation), `results/2026-12-06_ablation_seq1101_auto`.

## Next
Digital-vs-analog proxy study and cross-board replication (plan proposed 2026-12-06); pairs of knockouts; more shams in
confirmation (now every 3rd item) to firm up effects below 1 %.
