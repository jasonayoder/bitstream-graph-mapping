# 22 Input-free variance maximisation (2026-12-05/06)

User request: a NEW variance-maximisation experiment on the analog-wired board I (28D025075881B72E: wire J3-9 ICE_27
→ J3-19 ADC1), **with no inputs**, **clockless** (clocked only for testing).

## What went wrong first
The first attempt used iCEFARM's existing VarMax path (`variance` state, its own firmware). It returned one result
(0.814 for a constant) and then hung on the second bitstream; the board then stuck in `flashing_default` because the
iCEFARM VarMax firmware (USB model "pico-ice", two CDC ports) could not be put back into the bootloader. It recovered
when the worker restarted for the new image. The legacy `varmax` backend stays in bgm for comparison only.

## Setup (new path)
- **Firmware tone2** (`firmware/tone2_fw`, image `bmc/icefarm:v2-tone5-stream2-tone2`, `patches/icefarm_tone2`):
  tone_fw + `tonesrc=none` (GPIO 24 / FPGA pin 26 never driven: no stimulus) + per-segment ADC1 variance = mean
  |x[k] − x[k−1]| of consecutive ADC1 samples, decimated by `vdec` (25 → 10 kS/s, iCEFARM's rate) and raw (250 kS/s).
  Interlock S3 unchanged; H4 tone regression PASS; health 9/9 after applying.
- **Layout:** `twoin` 8×8 (`preset: fabric8`, inputs {N,E,S,W,own,0}, pin gene) with **`no_input: true`**: no pin-26
  route, no input buffer; the decoded bitstreams contain no pin-26 input (checked).
- **Task `varmax`:** one 200 ms segment, scored after a 100 ms settle (1,000 decimated samples); fitness = variance
  ÷ 4095 (counts also logged). **Clockless** (`clocked: false`; registers disabled, no clock).
- **Algorithm:** microbial ring GA, population 32; 3 h on board I.

## Smoke test (board I, clockless, no input; two repetitions agree)
| Design | Variance (counts, 10 kS/s) | ADC1 mean |
|---|---|---|
| constant 0 / constant 1 | 0.7 / 0.0 | 4 / 3,300 mV |
| one-node ring oscillator (own inverter) at the output | 119–124 | 2,175 mV |
| random genomes 2, 3 | 180–194 | 2,140–2,160 mV |
| other random genomes | ≈ 0 (constant outputs) | |

## Run (2026-12-05 21:44 → 2026-12-06 00:44)
372 generations, 5,370 evaluations; best training fitness 0.209 (≈ 855 counts), held-out re-measurements of the best
genome 0.178–0.199; health PASS (`results/2026-12-05_hw_varmax_noinput_clockless/`, plot `fitness.png`).
Re-measured 3× afterwards: **767, 772, 776 counts (fitness 0.187–0.190)**, ADC1 mean ≈ 1,730 mV — repeatable; the
training best (0.209) was the luckiest measurement of a noisy objective (selection keeps the maximum). The best circuit:
output at node (6, 0), an 8-node output cone with combinational loops (an autonomous oscillator, no clock, no input).
**Structure** ([figure](../figures/varmax_best_circuit.png), `tools/plot_twoin_circuit.py`): of the 8 nodes in the
output's structural cone only **2 matter** — node (6, 0) (output, = its A input) and node (7, 0) (= NOT (6, 0); its B is
the constant 0): a **2-node ring oscillator** with one inversion. The other 6 are dead branches (their output never
reaches the core, or the truth table ignores that input), including a 1-node self-oscillator at (5, 2).

![Evolved VarMax circuit](../figures/varmax_best_circuit.png)

The population median rose from 0 to ≈ 0.19 by generation ~50 and then plateaued.

## Notes / next
- The maximum possible is ≈ 1.0 (full-swing toggling every sample); 0.19 means a fast oscillation that the ADC sees as
  a noisy mid-level signal (mean ≈ 1.7 V) — the RP2350 ADC (≈ 500 kS/s, with its sample-and-hold) cannot follow a
  ring oscillator; slower, full-swing oscillations would score higher.
- Noise-aware selection (re-evaluating elites, as for the tone task) would avoid the lucky-maximum effect.
