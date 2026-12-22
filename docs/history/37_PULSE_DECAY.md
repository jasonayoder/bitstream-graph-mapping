# 37 Pulse-decay test: a pulse in an unclocked ring runs down (Phase 0 of the mortal-computing project) (2026-12-22)

WORKLOG item 21. The user brought a task written without knowledge of this lab ("Pulse-decay test on the pico2-ice
(Phase 0)") and asked for it to be adapted; decisions: production firmware only, no temperature part, board I; the
plan (`pulse_decay/PLAN.md`) was approved the same day. Results:
[`results/2026-12-22_pulse_decay/`](../../results/2026-12-22_pulse_decay/README.md).

## What was built (`pulse_decay/`)
- **Why Yosys / nextpnr:** the bgm fabric has no flip-flops clocked by the circuit itself (the lap counter). nextpnr
  chooses the wires, so each ring has ONE bitstream and pulse width and polarity are selected at run time.
- **Design** (`design.py` generates the Verilog; every ring, delay and pulse cell fixed to a logic cell): command
  frames over the stream firmware's one input bit per cycle; a pulse generator on the chip (`d0 & ~d[k]`, 8 widths of
  1–20 stage delays); the ring with an injection stage; a 24-bit ripple lap counter clocked by the ring; readout of
  ring level + count on pin 27; a calibration mode (the delay chain as an oscillator) and a lap mode (the ring itself
  as an oscillator, period two laps).
- **Checks without a board** (`build.py`, `sim.py`, `tests/slow/test_pulse_decay.py`): every fixed cell at its place
  with its truth table and the ring closed after routing; S3 and S4 (only pin 27 driven); an event-driven simulation
  of the synthesized netlist covering frames, pulse generator, ring, counter and readout.
- **Found on the way:** by lap count alone a pulse that died and one that grew until the ring was full look the same
  (the counter stops) — the readout got a ring-level bit. A first attempt at lap times with a twin build (one truth
  table changed) failed its own check: nextpnr placed and routed the twin differently; lap mode inside the same
  bitstream replaced it, and the whole sequence was re-run on the final bitstreams (the first sweep, on the earlier
  build, had shown the same pattern).

## Results (board I, 2,880 sweep trials, health checks passed after every stage)
- Control: 360 of 360 trials at 0 laps, ring idle. No pulse persisted in any condition.
- Compact rings (3–33 stages, 1.7–1.8 ns per stage): high pulses shrink by ≈ 0.3 ns per stage (16–22 % of the stage
  delay) and die within 1–5 laps; low pulses grow by the same amount until the ring is full.
- Spread-out 9-stage ring (4.7 ns per stage, long wires): the reverse and weaker — high pulses grow, low pulses
  shrink by 0.17 ns per stage and die after up to 23 laps (≈ 1 µs).
- 80 of 96 conditions gave the identical lap count in all 30 trials; no condition mixed fates.
- Supply-voltage desk study (schematic in `refs/`): fixed regulators; three default-closed solder jumpers (SJ4 core
  current, SJ5 bank 2, SJ6 all FPGA 3.3 V) are the intended places to cut for external or limited supplies.

## What it means
Unequal rise and fall delays make every unsustained pulse mortal on this chip, strongly and repeatably, with the
direction and rate set by the layout — and mixing compact and long-wire stages should allow lifetimes to be tuned.
Not shown yet: dependence on temperature or supply voltage (one board, room conditions). Recommendation given to the
user: yes, build on it, and measure the dependence on conditions next.
