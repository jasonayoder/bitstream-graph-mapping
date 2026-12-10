# Reference model and number formats (plan test T0.1, 2026-12-10)

Scope set by the user on 2026-12-10: Beer's code is the definition, oscillator dynamics only, start small.

## 1. The definition: Beer's `EulerStep`
```
for i:  input = I_i + sum_j w[j][i] * o_j           o = outputs of the previous step
        y_i  += stepsize * (1/tau_i) * (input - y_i)
for i:  o_i   = sigma(g_i * (y_i + theta_i))         sigma(x) = 1 / (1 + exp(-x))
```
`w[j][i]` is the weight from neuron j to neuron i. All states are updated from the old outputs, then all outputs.
Beer's class also has gains g (default 1), external inputs I, a Runge-Kutta step and a table-based sigmoid
(`FAST_SIGMOID`: 400 entries on [0, 15], linear interpolation, mirrored for negative arguments).

`ctrnn_fp/beer.py` is a line-by-line Python port. **Check:** its states and outputs are the same doubles as Beer's
compiled C++ for 3,000 steps on both test circuits, two initial conditions each (`tests/test_beer_port.py`).

## 2. The fixed-point model (`ctrnn_fp/fixed.py`)
This model is the definition of correct for the hardware: every operation is an integer operation that a 16 × 16
multiplier with a 32-bit accumulator, 16-bit memory words and adders can do.

| Quantity | Default format | Hardware meaning |
|---|---|---|
| weight, bias | signed 16 bits, 11 fraction bits (±16, step 0.0005) | one memory word; multiplier input A |
| output o | unsigned, 12 fraction bits (0 … 4096) | multiplier input B |
| accumulator | signed 32 bits, 23 fraction bits, wraps | the DSP block's accumulator; room for sums below ±256 |
| state y | signed 32 bits, 20 fraction bits, saturates | two memory words |
| rate k = dt/τ | unsigned 16 bits, scale chosen so the largest rate uses the top bit | one memory word |
| Euler update | y += (k · (net − y) + half) >> scale, with the **full** 33-bit difference | two 16 × 16 multiplies |
| sigmoid | 256-entry table of (σ − ½) on [0, 16), linear interpolation with an 8-bit fraction, mirrored | two table words and one multiply |

Gains are fixed at 1 (Beer's default); a network with other gains is refused. External inputs are in the model
(added to the accumulator) but unused for oscillators.

Sigmoid accuracy against the exact function (largest error over ±18): 256 entries with interpolation 2.1e-4
(1.0e-4 with 15-bit outputs), 512 with interpolation 1.5e-4; without interpolation 256 entries 7.8e-3, 1,024
2.0e-3, 4,096 5.9e-4. The table output is exactly mirror-symmetric and monotonic (`tests/test_fixed.py`).

## 3. Study: fixed point against Beer's float Euler on oscillators
`tools/format_study.py`; reference = float Euler with the same step and start. Period and amplitude are measured on
the state of neuron 1 over the second half of the run. "RK4" and "Beer's table" are Beer's own code and show how
large ordinary numerical differences are.

| Circuit and step | Float Euler period | RK4 vs Euler | Beer's table sigmoid | **Fixed point, default** |
|---|---|---|---|---|
| two-neuron oscillator, dt 0.01, 25,000 steps | 29.0096 | −0.033 % | −0.002 % | **−0.017 %** (amplitude −0.09 %) |
| two-neuron oscillator, dt 0.001, 250,000 steps | 29.0009 | −0.003 % | −0.002 % | **−0.017 %** (amplitude −0.10 %) |
| five-neuron walking CPG (`cpg.ns`), dt 0.1, 4,000 steps | 44.2542 | −1.118 % | −0.0005 % | **−0.001 %** (amplitude −0.001 %) |
| five-neuron walking CPG, dt 0.01, 40,000 steps | 43.8096 | −0.115 % | −0.0005 % | **−0.0001 %** (amplitude −0.004 %) |

No accumulator wrap and no state saturation occurred in any run.

What each format choice costs (period error; default in bold):

| Change from the default | two-neuron, dt 0.01 | two-neuron, dt 0.001 | CPG, dt 0.1 | CPG, dt 0.01 |
|---|---|---|---|---|
| **none** | −0.017 % | −0.017 % | −0.001 % | −0.0001 % |
| outputs 10 bits / 15 bits | −0.033 / −0.017 | −0.014 / −0.014 | +0.008 / −0.002 | +0.009 / −0.001 |
| state fraction 12 bits | −0.136 | **−1.65 (amplitude −15 %)** | −0.001 | −0.056 |
| state fraction 16 / 24 bits | −0.015 / −0.018 | −0.058 / −0.015 | −0.001 / −0.001 | +0.001 / −0.0001 |
| table 128 / 512 entries, interpolated | −0.045 / −0.005 | −0.043 / −0.003 | −0.005 / −0.0002 | −0.005 / +0.001 |
| table without interpolation, 256 / 4,096 entries | +0.519 / −0.005 | +0.507 / +0.007 | −0.003 / +0.002 | +0.001 / +0.003 |
| rate word 8 / 12 bits | −0.113 / +0.002 | +0.038 / −0.010 | **+0.500** / −0.016 | +0.123 / −0.058 |
| one multiply on a 16-bit window of (net − y), range ±8 | −0.015 | −0.014 | **+5.8** | **+5.7** |

Conclusions:
1. The default formats reproduce both oscillators to within the difference between Euler and Runge-Kutta in three
   of four cases, and to 0.02 % in the fourth. They are adopted as the starting formats.
2. The sigmoid table is the largest remaining error for the two-neuron circuit. 512 entries would cut it three-fold
   at the cost of two more block RAMs' worth of table words; decide when the table memory is laid out.
3. Interpolation is worth its multiply: a 256-entry interpolated table equals a 4,096-entry plain one.
4. The state needs at least 20 fraction bits once dt/τ is small; 12 bits destroys the oscillation at dt = 0.001.
5. The rate needs the full 16-bit word when time constants differ.
6. The Euler product must use the whole difference (two multiplies). The one-multiply shortcut saturates as soon as
   weights are large, and the error is gross.

## 4. What this fixes for the hardware datapath
Per neuron and step: N multiply-accumulates, two multiplies for the Euler update, one for the sigmoid interpolation,
so about N² + 3N multiplies per step plus a few cycles of bookkeeping (the plan's N² + 4N estimate stands).
Memory for one network: N² + 2N sixteen-bit parameter words, 2N words of state, 2N words of old and new outputs;
one shared sigmoid table of 256 sixteen-bit values and 256 twelve-bit differences.

## 5. Open points
- Only two circuits were studied. Before trusting the formats widely: more oscillators (random center-crossing
  circuits, larger N), and weights near ±16 with many inputs to probe the accumulator head-room.
- Agreement is measured by period and amplitude. Long trajectories drift in phase, as they do between Euler and
  Runge-Kutta; bit-exactness is demanded only between this model, the register-level simulation and the hardware.
