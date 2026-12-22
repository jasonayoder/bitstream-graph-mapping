# Board G demos and sanity checks (2026-12-22)

User, 2026-12-22: continue on board G for demoing sanity checks, try coarser time steps, no new firmware yet.

## What was added
| File | What |
|---|---|
| `tools/hw_run.py` | now has `Board`, one reservation for many evaluations (board G only, safety check per file) |
| `tools/hw_long_run.py` | long runs by chaining streams; every hand-over verified against the model |
| `tools/hw_random.py` | random networks of sizes 1–14 on the board |
| `tools/plot_run.py` | figure: board against Beer's float code |
| `tests/test_long_run_sim.py` | the chaining logic against the simulated core |
| `results/2026-12-22_board_G/` | traces, two figures, a README with the result table |

## Results in one paragraph
Every run on board G equals the fixed-point model bit for bit: the two-neuron oscillator for 8,088 steps at step
0.01 (2.8 periods, 24 chained streams), the five-neuron CPG for 1,164 steps, coarse steps up to 0.5, twenty random
networks of sizes 1 to 14 including full-scale weights, and the 1,024-entry sigmoid table bitstream. About 7,900
values compared, no mismatch. Health checks of G pass before and after. Table and figures:
`results/2026-12-22_board_G/README.md`.

## Chaining streams with today's firmware
A stream is at most 16,384 cycles and reloads the bitstream. The core's whole state is memory the loader can write,
so each stream begins by loading the network with the state where the previous one ended. Cost: about 1.6 s and
600 clock cycles per stream for N = 2 (the reload and the re-sent parameters); about 340 steps per stream for N = 2
with every 16th step read out. This is good for demos and checks, slow for evolution: note 09 plans the firmware
change that removes it.

## Time step
Rate words need dt/tau below 1 (rate scale 16..31), so step 0.5 is the coarsest tried with tau = 1. At step 0.2 the
two-neuron oscillator still tracks the fine-step curve closely; at 0.5 the period and amplitude are visibly off,
and the board reproduces exactly that (it equals float Euler at the same step). For demos, 0.05 to 0.1 is a good
trade: indistinguishable from the fine-step curve by eye and 5 to 10 times fewer steps.

## Not checked on hardware yet
Other boards; every DSP site (only nextpnr's placement); clock rates above 1 MHz; the 512-entry table.
