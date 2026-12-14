# Input-free variance maximisation, run 1: a circuit that makes noise by itself (2026-12-05)

**Question.** Can evolution find a circuit with **no input and no clock** whose output voltage changes as much as
possible — an autonomous oscillator found purely by selection? This revisits iCEFARM's variance-maximisation
("VarMax") experiment with a fabric that has no input route at all, on the board wired for analog readout.

**Setup.** Board I (the only analog-wired board: FPGA pin 27 is also wired to the RP2350's ADC input,
docs/reference/analog-wiring.md). Firmware tone2 (today `timed-analog-measurement`): no tone, one 200 ms segment, the
first 100 ms not scored, fitness = mean |difference| of consecutive ADC samples at 10 kS/s ÷ 4095. Mode `twoin` 8×8
with own/0 inputs, output-pin gene and **`no_input: true`** (no pin-26 route); **clockless** (`clocked: false`:
registers disabled, no clock). Microbial GA, population 32, 3 hours (2026-12-05 21:44 → 00:44). Config: [`config.yaml`](config.yaml).
(iCEFARM's own VarMax path was tried first and hung the board; see the journal.)

## Result
![Best and median training fitness per generation: the median rises from 0 to about 0.19 by generation 50, the best reaches 0.21](fitness.png)

| | |
|---|---|
| generations / evaluations | 372 / 5,370 |
| best training fitness | 0.209 (≈ 855 ADC counts) |
| re-measured 3× afterwards | **767, 772, 776 counts (fitness 0.187–0.190)**, ADC mean ≈ 1,730 mV |

The training best was the luckiest measurement of a noisy objective (selection keeps the maximum); the circuit's
true value is about 0.19, and it is repeatable.

![The evolved circuit on the 8×8 fabric: of the 8 nodes wired to the output only 2 matter — a two-node ring oscillator](varmax_best_circuit.png)

Of the 8 nodes in the output's structural cone only **2 matter**: node (6, 0) (the output) and node (7, 0) (= NOT
(6, 0)) form a **2-node ring oscillator** with one inversion. The other 6 are dead branches, including a 1-node
self-oscillator at (5, 2) whose output never reaches the core.

**Conclusion.** Evolution found an autonomous oscillator with no input and no clock. The score is far from the
maximum (≈ 1.0 = full-swing toggling every sample): the oscillation is so fast that the ADC sees a noisy mid-level
signal. Slower, full-swing oscillators would score higher, and re-evaluating elites would avoid rewarding lucky
measurements. Which nodes really matter on silicon was then tested by ablation
([`2026-12-06_ablation_varmax_*`](../2026-12-06_ablation_varmax_auto/README.md)). Full story:
[journal 22 — input-free variance maximisation](../../docs/history/22_VARMAX_INPUT_FREE.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml) | the resolved configuration (backend written with its former name `tone`) |
| [`summary.json`](summary.json), [`best.json`](best.json) | final numbers and the best genome |
| [`fitness.png`](fitness.png) | training fitness per generation (figure above) |
| [`remeasure.json`](remeasure.json) | the best genome measured 3 more times (segments, ADC variance, mean voltage) |
| [`varmax_best_circuit.png`](varmax_best_circuit.png) | the best circuit drawn on the fabric ([`tools/analysis/plot_twoin_circuit.py`](../../tools/analysis/plot_twoin_circuit.py)) |
| [`health.jsonl`](health.jsonl) | the board health check at the end of the run (passed) |
