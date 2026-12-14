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

## Pair knockout and second/third board, interleaved (2026-12-09 22:29-23:11; 150 rounds x 10 conditions each)
Bitstreams: `tools/build_pair_knockouts.py` ((4,4)+(5,6) both = 0 or both = 1; 2 tiles changed, S4 verified). Data `runs/interleaved2_{boardI,B6E5,0DD7}`;
digital readout only on B6E5 and 0DD7. Edge-rate effect (paired with the same round's originals; all CIs exclude the null except (6,6)):
| Knockout | board I | B6E5 | 0DD7 |
|---|---|---|---|
| (4,4) = 0 / 1 | +24.6 / +24.6 % | -36.5 / -37.6 % | -0.3 / -0.3 % |
| (5,6) = 0 / 1 | +16.7 / +17.0 % | -35.8 / -35.1 % | -2.6 / -2.5 % |
| pair = 0 / 1 | +32.5 / +32.8 % | -80.1 / -81.1 % | -2.9 / -2.9 % |
| (6,6) = 0 (negative control) | -1.7 % (n.s.) | -1.0 % (n.s.) | +0.1 % (n.s.) |
| core (7,4) B cut | +50.5 % | -70.6 % | -31.1 % |

- The effect of the two unconnected nodes is real on all three boards, identical for level 0 and 1, but its SIGN and size are board-specific.
- Pairs: sub-multiplicative on board I (1.246 x 1.167 = 1.45 vs 1.325), additive on 0DD7, super-multiplicative on B6E5 (0.635 x 0.642 = 0.41 vs 0.19).
- Board I's circuit was much steadier in this session (single-evaluation sd 13 % vs 53 % the evening before) and the var10k effects changed sign
  (-2...-5 % now vs +10...+12 % before): effect sizes depend on the oscillator's state. Temperature vs edge rate: +0.31 (I), -0.38 (B6E5), -0.33 (0DD7).
![matrix with pairs](../figures/rep2_matrix_pairs.png)

## CORRECTION (2026-12-10): the die-temperature reading depends on what the FPGA is doing
Check on board I (6 reads each, tone3 `temp0`/`temp1`, same bitstream, same board): const 0 / const 1 read 27.5-27.8 C (sd 0.1);
the 4 MHz-ish k4/div100 counter 27.5; the 17 MHz run-1 oscillator reads 1.4-5.4 C (sd ~1.5); the rep2 oscillator 28-33 C; a 6 MHz counter 24-33 C.
A real temperature cannot change 25 C between two bitstreams: the RP2350 temperature sensor shares ADC supply/reference with the
FPGA-side activity, so with an oscillating circuit the reading is an ACTIVITY-CONTAMINATED value. The temperature correlations quoted above
(r = +0.4...0.5 with edge rate; opposite signs on other boards) therefore do NOT establish a thermal effect; read them as correlation with a
supply-noise proxy. Valid only for quiet circuits. A trustworthy reading needs the sensor sampled while the FPGA is unconfigured / in reset
(firmware change, tone4) or an external sensor.
