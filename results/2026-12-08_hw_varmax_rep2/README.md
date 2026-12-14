# Input-free variance maximisation, replicate run (2026-12-08)

**Question.** [Run 1](../2026-12-05_hw_varmax_noinput_clockless/README.md) found a tiny 2-node ring oscillator with
fitness 0.19. Does a second run with another seed find something different — and better?

**Setup.** As run 1: board I (analog-wired), timed-analog-measurement firmware (then tone3), `twoin` 8×8 with own/0
inputs, pin gene, **no input, no clock**; microbial GA, population 32; seed **20261208**; 500 generations (4 hours).
Config: [`config.yaml`](config.yaml).

## Result
![Best and median training fitness per generation: steps up to 0.46 at generation 77 and 0.50 by generation 290; the median follows to about 0.40](fitness.png)

| | |
|---|---|
| generations / evaluations | 500 / 7,198 |
| best training fitness | 0.503 (held-out 0.48); run 1: 0.209 |
| re-measured | 5 repeats 0.446–0.494 (mean 0.473); 100 repeats mean 0.451, sd 7.8 % |

The 250 kS/s variance agrees with the 10 kS/s one, so this score is not an aliasing artefact (unlike many VarMax
values, see the [proxy study](../2026-12-06_proxy_varmax/README.md)).

![The replicate's best circuit on the fabric: 8 functional nodes with combinational loops](best_circuit.png)

The circuit has 8 nodes, all functional (NOT, XOR, buffer, XNOR and constants), with combinational loops; it
oscillates at about 7–9 MHz but swings strongly between evaluations.

**Ablation** ([`ablation_report.md`](ablation_report.md), [`ablation_figure.png`](ablation_figure.png), same pipeline as for run 1): all 23 core knockouts have
an effect; 4 knockouts of two **unconnected** nodes, (4,4) and (5,6), were flagged (+26 to +67 % edge rate) — but the
circuit drifts so much that the sham floor was 22 % (one sham +43 %). Settling this needed a drift-proof design:
[interleaved replication](../2026-12-09_interleaved/README.md) and the maps in
[`2026-12-09_rep2_ablation_maps`](../2026-12-09_rep2_ablation_maps/README.md).

The die-temperature values in these files (`temp_c`, the "die temp" panel) are **not a temperature**: the RP2350 sensor reading is contaminated by FPGA activity (correction of 2026-12-10, [journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md)). Do not interpret them.

**Conclusion.** A second seed found a much better and more complex oscillator (0.47 vs 0.19), and one whose behaviour
is far less stable, which makes ablation harder. Full story:
[journal 25 — VarMax replicate, temperature, ablation, interleaved replication](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml), [`summary.json`](summary.json), [`best.json`](best.json) | configuration, final numbers, the best genome |
| [`generations.jsonl`](generations.jsonl), [`fitness.png`](fitness.png) | statistics per generation and the curve drawn from them (`bgm report --plot`, drawn 2026-12-12) |
| [`remeasure.json`](remeasure.json) | the best genome measured 5 more times |
| [`best_circuit.png`](best_circuit.png) | the best circuit drawn on the fabric |
| [`ablation_report.md`](ablation_report.md), [`ablation_figure.png`](ablation_figure.png) | the ablation pipeline's report and fabric map |
