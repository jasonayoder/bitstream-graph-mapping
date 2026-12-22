# Wider checks and first optimisation of the core (2026-12-22)

Offline only. Follows note 05; where the two differ, this note is current.

## 1. Random networks through the hardware design (simulation)
`tests/test_core_random.py`: ten random networks loaded one after another into ONE simulated core over the input
pin, sizes 1, 2, 3, 5, 7, 8, 11, 14, with weights and biases either uniform over the whole range or all at the two
extremes, time constants 1 to 10, steps 0.01 to 0.1, start states up to the saturation limits. **Every state and
output of every network equals the fixed-point model** (at least 11 steps each).

A fact that fell out: with at most 14 inputs of magnitude at most 16, the weighted sum stays below 224, inside the
32-bit sum's limit of 256. The sum cannot wrap in this core. (At 16 neurons it could.)

## 2. Formats on many oscillators (model against Beer's float Euler)
`tools/oscillator_study.py`: random center-crossing networks, step 0.05, 8,000 steps; six regular oscillators per
size (cycle lengths constant within 1 % in the float run); worst case over the six:

| N | period error %, 256-entry table | amplitude error %, 256 | period error %, 1,024-entry table | amplitude error %, 1,024 |
|---|---|---|---|---|
| 2 | 0.061 | 0.038 | 0.025 | 0.016 |
| 3 | 0.044 | 1.230 | 0.008 | 0.363 |
| 4 | 0.038 | 0.043 | 0.010 | 0.019 |
| 6 | 0.034 | 1.514 | 0.010 | 0.021 |
| 8 | 0.010 | 0.056 | 0.028 | 0.041 |
| 10 | 0.026 | 0.245 | 0.043 | 0.223 |
| 12 | 0.011 | 0.026 | 0.005 | 0.019 |
| 14 | 0.114 | 0.859 | 0.068 | 0.093 |

- Periods agree within about 0.1 % at every size. No sum wrapped and no state saturated in 48 networks.
- Amplitude is the weaker measure: a few circuits differ by 1 to 1.5 % with the 256-entry table. A 1,024-entry
  table brings the worst case to 0.4 %. The sigmoid table is the largest error source, as note 03 suggested.
- Two of the networks drawn oscillated irregularly (cycle lengths varying in the float run itself). They are
  skipped: one period is not a meaningful measure there, and any two numerical methods drift apart.

## 3. Changes to the core
| Change | Effect |
|---|---|
| Weighted sum pipelined (address, operands, accumulate overlap) | N + 2 cycles instead of 3N; a neuron takes N + 17 cycles (was 3N + 15) |
| Sigmoid table size selectable at build time: 256, 512 or 1,024 entries (`build_net.py --tab-bits`) | accuracy as in §2; 4, 6 or 9 block RAMs in total |
| Read-out interval: only every 2^d-th step is sent (configuration bits 11:8, `--dec`) | steps that are not sent cost no read-out time: with d = 3 a stream reaches about 6 times as many steps |
| Rounding of the Euler product as ((x >> (KS-1)) + 1) >> 1; rate scale limited to 16..31 | same result as the model, no variable constant |

Configuration word now: N = bits 3:0, rate scale minus 16 = bits 7:4, read-out exponent = bits 11:8, run = bit 15.

All of it is covered by tests; the suite has 25 tests (about 7 minutes).

## 4. On the chip after the changes
| | 256-entry table | 1,024-entry table |
|---|---|---|
| Logic cells (of 5,280) | 1,404 | 1,412 |
| Block RAMs (of 30) | 4 | 9 |
| DSP blocks (of 8) | 1 | 1 |
| Clock estimate | 16.4 MHz | 17.0 MHz |

Both bitstreams pass `tools/check_bitstream.py`.

Speed at the stream firmware's 1 MHz clock, without read-out: N = 2: 38 cycles per step, about 26,000 steps per
second; N = 14: 434 cycles per step, about 2,300 steps per second.

## 5. Not done
- **Size.** The changes saved cycles, not cells: still about 1,400. The cells are in the wide adders, shifts and
  registers of the Euler product and in the serial shell. Three such cores would fit; more needs a leaner datapath.
- **Clock.** About 16 MHz: enough for 1 MHz stepping, not for 48 MHz. Needs the product registered.
- External inputs and motor outputs; several networks per bitstream; more than 14 neurons.
- Post-synthesis simulation; anything on a board.
