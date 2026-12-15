# Replicate oscillator: knockouts on nine boards and the interleaved test (2026-12-09)

**Question.** The [replicate oscillator](../2026-12-08_hw_varmax_rep2/README.md) seemed to react to two nodes with no
wire to its output, (4,4) and (5,6). Is that real, given how much the circuit drifts — and does it happen on other
boards?

**Setup.** (1) The ablation's knockouts measured on the nine boards in the block design (k = 20, digital readout).
(2) An **interleaved** design on board I that is immune to slow drift: 150 rounds, in each round all 9 conditions
(the original twice, the knockouts, a negative control) in random order; each knockout is compared with the two
originals *of the same round* (paired test); the two originals against each other give the null. Board names in the figures are serial prefixes: 800C = F, C47D = A, 0DD7 = C, 776A = D, BD03 = H, B6E5 = G, 28D0 = I, 34F6 = E, EFB5 = B ([`lab/yatima/boards.yaml`](../../lab/yatima/boards.yaml)).

## Result
![Knockout × board table of edge-rate changes (blue = slower, red = faster, hatched = inside the noise floor): core knockouts stop or change the oscillator everywhere; the unconnected nodes (4,4) and (5,6) speed it up on board I (28D0, +52 to +67 %) and slow it down on G, E and B, with little effect on the stable boards](matrix.png)

![The fabric map of the interleaved test on board I: knocking out (4,4) speeds the oscillator up by 67 %, (5,6) by 52–54 %, the negative control (6,6) does nothing](fabric.png)

| Knockout (interleaved, board I) | edge rate | ADC variance |
|---|---|---|
| (4,4) = 0 / 1 (unconnected) | +67 % / +67 % | +10.9 % / +10.2 % |
| (5,6) = 0 / 1 (unconnected) | +54 % / +52 % | +11.5 % / +11.7 % |
| (6,6) = 0 / 1 (negative control) | +0.9 % / −1.7 % | +0.1 % / −1.4 % |
| core (7,4) input B cut | +119 % | −4.2 % |

Null (original vs original): −0.5 % / +0.8 %. All 95 % confidence intervals for (4,4) and (5,6) exclude the null
(p < 10⁻⁴); (6,6)'s do not.

![Drift of the original circuit over the 150 rounds (top: two slots per round, the frequency swings between 0.3 and 9 MHz) and the per-round paired effect of each knockout (bottom); the middle panel shows a die-temperature reading that is not valid](drift.png)

The die-temperature values in these files (`temp_c`, the "die temp" panel) are **not a temperature**: the RP2350 sensor reading is contaminated by FPGA activity (correction of 2026-12-10, [journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md)). Do not interpret them.

**Conclusion.** On board I, two nodes **with no wire to the output** really change the oscillator, the same for
level 0 and 1, under a drift-proof design. On the five stable other boards the effect is absent in the block design;
on unstable boards it is large and opposite in sign — board-specific, or a property of the circuit's state. The pair
test on more boards followed in [`2026-12-10_rep2_pair_maps`](../2026-12-10_rep2_pair_maps/README.md). Full story:
[journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md).

**Later (2026-12-15):** what each node of this circuit carries, and how much the wire that reads it changes the circuit: [node probe](../2026-12-15_node_probe_varmax/README.md) (journal 32).

## Files
| File | What |
|---|---|
| [`matrix.png`](matrix.png) | knockout × board table (block design, interleaved on board I) |
| [`fabric.png`](fabric.png) | the interleaved effects drawn on the fabric (board I) |
| [`drift.png`](drift.png) | the original's drift and the per-round effects |
| [`ablation_report.md`](ablation_report.md) | the ablation pipeline's report on board I (same as in the replicate's folder) |
| [`interleaved_report.md`](interleaved_report.md) | the interleaved test's report (board I) |
