# Evolving on real hardware: a falling-edge detector, seed 1 (2026-12-03)

**Question.** Does evolution work the same on a real FPGA as in the simulator? The task is the simplest sequence
detector: output 1 in the cycle after the input went 1 → 0 (`seq-detect`, pattern `10`, a falling-edge detector).
This was bgm's first evolution run on a board, so it also tests the whole hardware path over hours.

**Setup.** Board C, iCEFARM state `stream` (today `clocked-digital-stream`: the firmware steps the FPGA clock at
1 MHz, one input bit per cycle, and samples the output every cycle). Mode `twoin`, 8×8 fabric, own/0 inputs and
output-pin gene (the "core arm"); microbial GA (population 32), seed 20261203, 3 hours of evaluation time; every
bitstream passed the safety checks before it was sent; health check at the end (passed). Config: [`config.yaml`](config.yaml).

## Result
![Best and median training fitness and held-out fitness per generation on hardware: a jump to about 0.83 at generation 25, the population follows by generation 80, then a plateau](fitness.png)

| | |
|---|---|
| generations / evaluations | 408 / 5,879 in 3 h |
| best training fitness | 0.835 |
| held-out balanced accuracy | **0.837 — not solved** (plateau from generation ~170) |

**Hardware vs model.** The same configuration and seed in simulation reached 0.942; the two runs are identical up to
generation 3 and then diverge at a genome whose circuit contains an oscillating loop (0.488 on hardware, 0.500 in the
model). In a sample of 800 hardware evaluations, **all 718 genomes whose model settles scored exactly the same on
hardware**; 74 of the 82 with oscillating loops differed. Re-testing the 12 best genomes 3× on board C and once on
board E gave the recorded 0.835 every time ([`oscillating_retest.json`](oscillating_retest.json)): the hardware is deterministic and
board-independent for them.

**All evaluations, not a sample (offline, 2026-12-13).** [`tools/analysis/hw_vs_model.py`](../../tools/analysis/hw_vs_model.py) re-simulated all 5,879
hardware evaluations of this run with the stimulus of their generation: **5,358 of the 5,359 genomes whose model
settles score exactly the same on hardware**; 433 of the 520 with oscillating loops differ ([`hw_vs_model.json`](hw_vs_model.json),
figure [`hw_vs_model.png`](hw_vs_model.png)). The one exception (generation 238, evaluation 11: model 0.831, hardware 0.500, i.e. chance)
was evaluated only once; a hardware re-test would tell a measurement glitch from a real difference.

**Conclusion.** Hardware evolution works and agrees with the model wherever the model can predict the circuit; where
circuits contain real oscillators, hardware and model part ways. One seed says nothing about which is better — see
seeds 2 and 3 ([`_s2`](../2026-12-03_hw_seq10_fabric8_core_s2/README.md),
[`_s3`](../2026-12-03_hw_seq10_fabric8_core_s3/README.md)). Full story:
[journal 20 — bgm hardware rollout](../../docs/history/20_BGM_HARDWARE_ROLLOUT.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml) | the resolved configuration (backend written with its former name `stream`) |
| [`summary.json`](summary.json) | final numbers, best genome, health result |
| [`best.json`](best.json) | the best genome with its training and held-out scores |
| [`fitness.png`](fitness.png) | the figure above |
| [`oscillating_retest.json`](oscillating_retest.json) | the 12 best distinct genomes re-evaluated on boards C (3×) and E (1×) |
| [`health.jsonl`](health.jsonl) | the board health check at the end of the run (passed) |
| [`meta.json`](meta.json) | bgm version, git commit, library versions, start time |
