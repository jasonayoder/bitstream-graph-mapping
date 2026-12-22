# The CTRNN core: first complete design, verified in simulation (2026-12-22)

> Timing, configuration word and resource numbers were updated the same day: see note 06 §3 and §4.

Offline only. Nothing has run on a board. No code here imports `bgm` (the folder may move to its own repository).

## 1. What exists
| File | What |
|---|---|
| `rtl/core/ctrnn_core.v` | the datapath: one DSP block as multiplier, four block RAMs, an 18-state sequencer |
| `rtl/core/ctrnn_top.v` | the core with a serial read-out (dout, sync) and a serial loader (din), on the stream pins |
| `ctrnn_fp/image.py` | the compile step: network -> memory words; loader bit stream; expected values |
| `tools/build_net.py` | writes the memory images, `params.vh` and the expected values for one network |
| `tools/sim_net.sh` | register-level simulation, driven like the stream firmware |
| `tools/build_bitstream.sh` | yosys (without `-dsp`) -> nextpnr -> icepack, with a resource report |
| `tools/check_bitstream.py` | stand-alone safety check (same constants as bgm's firmware check; port check by decode) |
| `tests/test_core_sim.py` | the four tests below |

## 2. How the core works
One neuron per `go`: N cycles-triples of multiply-accumulate over the old outputs, fetch state and rate, the Euler
product from three 15-bit slices of the difference (each fits the multiplier's signed input), saturating state
update, then the sigmoid (mirror, table, interpolation). New outputs go to a second bank that swaps with the old one
after the last neuron, which gives Beer's update order. All arithmetic is that of `ctrnn_fp/fixed.py`, default
formats. Cost per neuron: 3N + 15 cycles; the read-out adds 48.

Everything about a network is memory content: weights, biases, rate words, initial states and outputs. The number
of neurons (up to 14) and the rate scale are registers. So **one bitstream runs any network up to 14 neurons**:
- from the bitstream: `build_net.py` writes the block RAM initial contents (no logic change, same place and route);
- at run time: frames on the input pin write parameter and state words and the configuration
  (format in the header of `ctrnn_top.v`; `image.load_stream` builds the bits). 27 cycles per word.

## 3. Verification (register-level simulation with yosys' cell models for the DSP block)
| Test | Result |
|---|---|
| two-neuron oscillator, two start states, 400 steps each | every state (32 bits) and output equals the model |
| five-neuron walking CPG, 140+ steps | every state and output equals the model |
| bitstream holds the two-neuron circuit; the five-neuron CPG is loaded over the input pin | the 500+ values after the load equal the model of the loaded network |

Whole suite: 23 tests pass (`cd ctrnn && ../.venv312/bin/python -m pytest -q`, about 3.5 minutes).

## 4. On the chip (nextpnr, UP5K)
| | Fixed N (first version) | With run-time N, rate scale and loader |
|---|---|---|
| Logic cells | 900 of 5,280 (17 %) | 1,452 (27 %) |
| Block RAMs | 4 of 30 | 4 of 30 |
| DSP blocks | 1 of 8 | 1 of 8 |
| Clock estimate | 24.6 MHz | 18.4 MHz |

- The bitstream is 104,090 bytes and passes the stand-alone check and (run by hand once) bgm's own S3 + S4.
- Not optimised. The variable shifts for the run-time rate scale cost about 550 cells; the multiplier output is not
  registered, which limits the clock. Both are fine for the stream firmware's 1 MHz stepped clock.
- At 1 MHz: 69 cycles per neuron with read-out for N = 2, so about 7,000 steps per second without read-out
  pauses, about 118 steps inside one 16,384-cycle stream with full read-out.

## 5. Known limits and next improvements
1. N <= 14 (parameter memory of 256 words). Larger N needs more parameter RAMs.
2. No external inputs or motor outputs yet (oscillators only, as decided).
3. Read-out sends everything; a decimation option would allow longer runs per stream.
4. Size and speed: register the product, share the adders, fix the rate scale per build as an option.
5. The loader has no check that the core is idle; the sender waits 128 cycles after halting.
6. Several networks per bitstream (seven DSP blocks and 26 block RAMs are free) is not started.
7. Post-synthesis simulation has not been run; the first hardware test covers that gap.
