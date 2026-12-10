# 25 VarMax replicate (rep2), temperature, ablation and interleaved replication (2026-12-08/09)

Data (untracked): `runs/2026-12-08_hw-varmax-fabric8-noinput-clockless-rep2`, `runs/ablation_varmax_rep2`, `runs/cross_rep2`,
`runs/interleaved_rep2_boardI`; figures/report in `results/2026-12-09_rep2_ablation_maps/`. Tools: `tools/interleaved.py`,
`tools/plot_ablation_maps.py`, `firmware/tone3_fw` (patch `patches/icefarm_tone3`).

## Evolution replicate (seed 20261208, board I, 500 generations, 4 h)
Best training fitness 0.503 (held-out 0.48), median 0.40; run 1 reached 0.209 / 0.189. Remeasured: 5 reps 0.446-0.494 (mean 0.473);
100 reps (tone3) mean 0.451, sd 7.8 %. 250 kS/s variance agrees with 10 kS/s (not an aliasing artefact). Circuit: 8 nodes, all
functional (NOT/XOR/BUF/XNOR + constants), combinational loops; ~7-9 MHz. Plateau from generation ~300.

## Temperature (tone3, RP2350 die sensor, ~±1 °C noise)
Over 1,530 evaluations of the original circuit: r(edge rate, temp) = +0.52, r(var10k, temp) = +0.44. Direction (self-heating vs
effect) cannot be separated from this data.

## Ablation (block design) and cross-board
Core 23/23 effects. 4 unconnected nodes flagged (4,4), (5,6) at both levels (+26...+67 % edge rate) - but sham floor 22 %, one sham +43 %.
Cross-board (k = 20, 8 boards): effects absent on the 5 stable boards (|change| <= 6 %, one -18 %), large and opposite in sign on unstable
boards (sd 7-138 %).

## Interleaved replication (board I, 150 rounds x 9 conditions, randomized order, paired within round)
Null (orig_a vs orig_b): mean -0.5 % (var10k), +0.8 % (edge rate), no difference. Single-evaluation sd 34-53 % (the circuit swings 0.3-9 MHz).
| Knockout | edge rate | var10k |
|---|---|---|
| (4,4) = 0 / 1 | +67 % / +67 % | +10.9 % / +10.2 % |
| (5,6) = 0 / 1 | +54 % / +52 % | +11.5 % / +11.7 % |
| (6,6) = 0 / 1 (negative control) | +0.9 % / -1.7 % | +0.1 % / -1.4 % |
| core (7,4) B cut | +119 % | -4.2 % |
All 95 % CIs for (4,4), (5,6) exclude the null (p < 1e-4); (6,6) does not.
So on board I the effect of two nodes with no wire to the output is real under a drift-proof design, and identical for level 0 and 1.
But it does NOT appear on the 5 stable other boards (block design, k = 20, digital only): board-specific, or the circuit's mode on I.
Hypotheses (untested): the knockouts remove input routing that loaded a core net; knockouts also suppress the original's deep dips.
Next: pairs of knockouts, interleaved design on a second board where the oscillator is unstable, wire-vs-no-wire on board I.

![matrix](../figures/rep2_matrix.png)
![fabric](../figures/rep2_fabric.png)
![drift](../figures/rep2_drift.png)
