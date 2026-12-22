# Plan: sensor inputs and motor outputs, towards an inverted pendulum (not built)

User, 2026-12-22: plan "to be able to feed in input from the pico2ice board with angle sensors for an inverted
pendulum task, for instance."

## 1. The loop to build
```
angle sensor(s) --> RP2350 (reads, scales) --> FPGA pin 26 (serial frames) --> CTRNN core
motor driver <-- RP2350 (PWM, limits)      <-- FPGA pin 27 (serial read-out) <-- motor neuron outputs
```
The RP2350 stays the only thing that talks to the outside world; the FPGA link stays the two stream pins that are
proven today. So the interlock and the safety masks do not change.

## 2. Core changes (offline, simulation first; no approval needed)
1. **Inputs as extra entries of the weighted sum.** A sensor is treated like the output of a neuron that is never
   updated: its value (0..1, 12 bits) sits in the output memory after the N neurons, and each neuron has a weight
   for it in the parameter memory. No new arithmetic: the multiply-accumulate loop just runs over N + S terms.
   Signed quantities (angle left/right) use an offset (0.5 = upright) or two sensor entries.
2. **Writing a sensor value** = one loader frame (27 cycles) into that memory cell while the core runs; the core
   picks it up at the next step. The loader needs a "write when idle" guard that it lacks today (note 05 §5).
3. **Constant external input per neuron** (Beer's I): two words per neuron that preload the sum. Cheap, and makes
   the core complete with respect to Beer's class.
4. **Motor read-out**: a short frame with only the chosen neurons' outputs every step (16 bits each), instead of
   the 48-bit debug read-out.
5. Fixed-point model and `image.py` get the same features first; tests as for the oscillators (bit-exact).
Budget: parameter memory holds N x (N + S) + 2N words in 256, e.g. N = 10, S = 4 fits (160 words).

## 3. Sensors on the pico2-ice (facts from `docs/reference/pin-map.md`)
| Sensor type | RP2350 side | Wiring |
|---|---|---|
| potentiometer on the pendulum axis (analog angle) | ADC1–ADC7 = GPIO 41–47, 12 bits | 3.3 V, GND and one header pad per channel on J3; ADC2 shares the BOOT button, ADC7 has a protective resistor |
| magnetic angle sensor with I2C (AS5600 class, 12 bits) | GPIO 2, 3 (pull-ups fitted) | 4 wires on J2-35/37 |
| incremental (quadrature) encoder | two free PMOD pins, GPIO 32–39, counted by a PIO program | 2 wires per encoder; also gives cart position |
| motor command | one or two free PMOD pins as PWM + direction | to an external motor driver, never to the FPGA |

## 4. Firmware (a new mode; needs the go-ahead like note 09)
A closed-loop mode on top of note 09's firmware: per control step the RP2350 reads the sensors, sends one frame per
sensor, clocks the FPGA for one network step, reads the motor frame, sets the PWM, and logs. Timing estimate for
N = 8, S = 3 at the 1 MHz stepped clock: 8 x 28 cycles of network + 81 cycles of sensor frames + about 40 of motor
read-out, about 350 µs, so a control rate near 2.8 kHz; the pendulum needs 100–500 Hz. The network's time step is
tied to real time: dt = control period / time scale.

Safety of a physical rig is the firmware's job: motor off at start, on any error and on watchdog; PWM clamp; angle
and travel limits (limit switches) that cut the drive; a maximum run time; the PC can only shorten these.

## 5. Stages, each useful by itself
| Stage | What | Needs |
|---|---|---|
| P0 | Pendulum simulation in Python (cart-pole equations) with the fixed-point CTRNN in the loop; evolve or hand-set a controller; this fixes N, S, the scaling and the control rate | offline |
| P1 | Core with inputs and motor read-out, bit-exact against the model in simulation | offline |
| P2 | The same on board G with today's firmware and the pendulum simulated on the PC: each stream is a few control steps, chained as in note 08. Slow (about 1.6 s per stream) but it proves the whole loop | board G, no new firmware |
| P3 | Pendulum simulated inside the RP2350 firmware, closed loop at full rate: controllers are evaluated on the board in milliseconds. Also the fast path for evolving controllers on hardware | new firmware (go-ahead) |
| P4 | The real rig: sensors and motor driver wired to one board, firmware reading real sensors | hardware, go-ahead, a board outside the hub |

## 6. Questions for the user
1. Which pendulum: cart on a rail, rotary (Furuta), reaction wheel? Is there a rig already?
2. Which sensors and interface (potentiometer, I2C magnetic, quadrature), how many (angle only, or cart position too)?
3. Which actuator and driver, and its supply? This decides the PWM pins and the safety limits.
4. Should the controller follow your earlier CTRNN pendulum code (`EASy/.../evolve_inverted_pendulum_ctrnn.py`:
   sensor and motor weights, 2*sigma - 1 motor output) or Beer's convention (external inputs, outputs times gain)?
5. Is P3 (pendulum simulated on the RP2350) wanted as its own goal for hardware-in-the-loop evolution?
