# Board G, 2026-12-22: oscillators and random networks on hardware

**Question.** Does the CTRNN core on a real board compute exactly what the fixed-point model computes, over whole
oscillations and for networks of every size, and how does the time step change the result?

**Setup.** Board G only, existing stream firmware (worker image `bmc/icefarm:bgm-v4-1`, 1 MHz stepped clock), one
bitstream (`tools/build_bitstream.sh`), networks loaded at run time. Long runs chain streams
(`tools/hw_long_run.py`): each stream starts by loading the state where the last one ended. Every value read from
the board is compared with the model; a run is reported only if all are equal. Health check of G before, between
and after: pass.

**Results.**

| Run | Time step | Streams | Steps on the board | Values compared | Mismatches |
|---|---|---|---|---|---|
| two-neuron oscillator | 0.01 | 24 | 8,088 | 1,056 | 0 |
| two-neuron oscillator | 0.05 | 6 | 1,470 | 744 | 0 |
| two-neuron oscillator | 0.2 | 2 | 232 | 464 | 0 |
| two-neuron oscillator | 0.5 | 1 | 116 | 232 | 0 |
| five-neuron walking CPG | 0.1 | 12 | 1,164 | 780 | 0 |
| five-neuron walking CPG | 0.5 | 3 | 123 | 615 | 0 |
| ten random networks, sizes 1–14 (`random_networks.json`) | 0.01–0.1 | 10 | 8–239 each | 1,865 | 0 |
| two-neuron oscillator, 1,024-entry sigmoid table bitstream | 0.05 | 3 | 735 | 372 | 0 |
| ten random networks on the 1,024-entry bitstream | 0.01–0.1 | 10 | – | 1,865 | 0 |

![Two-neuron oscillator on board G at four time steps: the board's states lie on Beer's float Euler curve at the same step; at steps 0.2 and 0.5 both drift from the fine-step reference](beer2_time_steps.png)

![Five-neuron walking pattern generator on board G at two time steps](cpg5_time_steps.png)

**Reading the figures.** Red dots are states read from the board, the thin blue line is Beer's float Euler code at
the same time step, the grey line a float run with step 0.001. Up to step 0.05 all three coincide. At 0.2 and 0.5
the board still follows the float Euler line of that step, and both leave the grey line: that gap is the price of a
coarse time step, not of the hardware.

**Files.** `*.json` traces (step number, states and outputs as integers; `tools/plot_run.py` draws them).
