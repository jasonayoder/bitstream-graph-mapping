# First hardware runs of the CTRNN core (2026-12-22, board G)

Go-ahead (user, 2026-12-22): "Board G is free, you can talk to icefarm, just use only board G."
Worker image `bmc/icefarm:bgm-v4-1`, state `clocked-digital-stream` (bgm's stream firmware, unchanged). No firmware
or image was changed. Runner: `tools/hw_run.py` (stand-alone iCEFARM client, refuses every board except G, runs
`tools/check_bitstream.py` first, always releases the reservation).

## Results
| Step | What | Result |
|---|---|---|
| 1 | health check of G (repository tool, ring oscillator count) | PASS |
| 2 | two-neuron oscillator from the bitstream, 250 kHz stepped clock, 16,384 cycles | 240 values (32-bit state + output, 120 steps x 2 neurons): **0 mismatches** against the fixed-point model |
| 3 | health check | PASS |
| 4 | the same at 1 MHz | 240 values, **0 mismatches** |
| 5 | bitstream holds the two-neuron circuit; Beer's five-neuron CPG loaded at run time over the input pin, 1 MHz | 204 values of the loaded network, **0 mismatches** |
| 6 | health check | PASS |

One client-side error happened before step 2 (a wrong constructor call in the runner, nothing was sent); fixed.
Each run takes about 11 s, almost all of it iCEFARM flashing the state's firmware for the reservation.
Raw sampled bits: `build/nets/hw_beer2/hw_G_*.json` (not in git).

## What this establishes
- The DSP block, the block RAMs with contents from the bitstream, the sequencer and the serial shell behave on
  silicon exactly as in simulation and in the model, including signed-by-unsigned multiplication.
- Parameters and state can be replaced at run time over the existing stream pins: a different network (different
  size) ran correctly without a new bitstream. No new firmware was needed for this.
- The hand-run safety path works: the bitstream passed the stand-alone check and the firmware accepted it.

## Limits seen
- One stream is at most 16,384 cycles and every stream reloads the bitstream, so a run is about 430 steps of the
  two-neuron circuit without read-out (its period is about 2,900 steps at dt = 0.01). Seeing whole oscillations on
  the board needs either a larger step, or firmware that continues a run across streams without reloading. The
  second is a firmware change and needs its own go-ahead.
- Only board G, only one DSP site (where nextpnr placed it), only the 256-entry table variant.
