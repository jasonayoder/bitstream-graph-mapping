# 40 Reservoir computing in unclocked logic: Haynes et al. 2015 reproduced on board C, and a reservoir on a running input (2026-12-31)

WORKLOG item 26. The user asked whether reservoirs with the echo state property are "even remotely feasible" on the
fabric, then gave board C for a night: "see if you can produce a reservoir capable of performing that same type of
functionality as the first autonomous boolean network paper … Give incremental reports on each experiment … research
more papers … be sure to record them." Results:
[`results/2026-12-31_pulse_ring_reservoir/`](../../results/2026-12-31_pulse_ring_reservoir/README.md); the full log
of the night, with the paper's summary: `pulse_decay/RESERVOIR_NOTES.md`.

## What was built
- `design3.py` / `reservoir.py` / `analyze_reservoir.py`: the Phase 1 pulse ring driven at the stream's 1 µs step
  (found in simulation: OR injection latches a driven ring full; XOR injection does not).
- `design4.py` / `frames4.py` / `xres.py` / `analyze_xres.py` / `analyze_xstream.py` / `analyze_xesp.py`: the paper's
  circuit — an XOR node with two delay lines of inverter pairs (or, new, buffer pairs) — in several copies, with a
  shell on the chip's 48 MHz oscillator that plays the input and captures the node and points on the lines. The
  unmodified pin check shaped two details: pin 35 only clocks one toggling register, and the oscillator is taken
  through ordinary routing to an in-fabric global buffer.
- Simulation support for the oscillator (`sim.py`) and six more simulation tests.

## What came out (board C, all health checks passed)
1. The ring at the 1 µs step: repeatable, no memory (negative).
2. The paper's delay pairs: word-specific complex transients; consistency windows 646–1,458 ns; 2-bit words classified
   with less than 10 % error for 333–729 ns after an 83 ns word; 3- and 4-bit words for 229–604 and 104–521 ns.
3. Buffer pairs instead of inverter pairs make the transient fade (ones 51 → 4 % of samples; all trials return to
   the fixed point): the project's rise/fall asymmetry as a fading knob.
4. A running 48 Mbit/s input: lightly damped reservoirs are chaotic (no echo state property); with about half
   buffer pairs and long, nearly equal delays the reservoir follows its input (repeats differ in 1–4 % of samples),
   a linear readout on unseen sequences recalls about nine bits (memory capacity 9.4) and computes XOR of earlier
   bits at 79–88 % (linear memory: 50 %); parity of three fails.
5. Echo state property measured with pairs of sequences: the trace of a different past decays from 42 % to 11 % of
   signal values within 300–600 ns (floor 1.6 %) in the damped reservoirs, not at all in the lightly damped one.

## Things to remember
- Some placements break the 48 MHz capture shell (two builds returned garbage; another seed fixed one). Cause open;
  `xres.py` checks every run (first samples 0, 0, first input bit) and only builds at 100 % count.
- The same nominal reservoir differs between builds (capacity 6.0 and 4.7).
- Board C was taken out of items 24 and 25 for this (its item 24 run stopped cleanly after 164 of 288 blocks).
