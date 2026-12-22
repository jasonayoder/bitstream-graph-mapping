# Task: pulse-decay test on the pico2-ice (Phase 0), in the bgm lab

The user's request (2026-12-22), adapted to this lab at the user's request and with the user's decisions applied:
production firmware only, no temperature part, board I now. The original text is in WORKLOG item 21.

## Why this matters
This is the first experiment in a project about precarious mortal computing on an FPGA, using Beer & Di Paolo's (2023)
ideas of processual and thermodynamic fragility. The plan is to treat a pattern of pulses circulating in unclocked
logic as the "organism", and the FPGA configuration as its medium. That only makes sense if a pulse circulating in a
ring physically runs down when nothing sustains it (for example by shrinking a little every lap because rise and fall
times differ), and if the speed of that decay depends on physical conditions. The job is only to find out whether that
happens on the iCE40UP5K, and how. Nothing beyond this is to be built.

## Hardware and tools
- One board through iCEFARM: board I (never board C). Production firmware only (`clocked-digital-stream`: the RP2350
  steps the FPGA clock on pin 35 at 125 kHz–1 MHz, puts one input bit per cycle on pin 26, samples pin 27 and up to 8
  more pins — 18, 19, 20, 21, 23, 25, 9, 11 — every cycle; at most 16,384 cycles per upload). If something needs new
  firmware: stop and report.
- Yosys, the repository's nextpnr-ice40 (`ctrnn/build/tools/`), IceStorm; precedent `timing/bram/loader/`.
- Safety: no design drives FPGA pins 26 or 35; every bitstream passes the firmware interlock rules (S3) and the full
  pin check (S4) with exactly its output pins before upload; no change to the safety code; only bitstreams the
  toolchain generates from the HDL (no editing, no mutation, no bgm genome compiler); never two outputs on one net.

## What to build
1. **Ring:** N non-inverting LUT stages; with no injected pulse it must sit still. N = 3, 5, 9, 17, 33; for N = 9 also a
   compact (adjacent tiles) and a spread-out placement. `SB_LUT4` cells instantiated directly, kept, placement fixed;
   the combinational loop allowed for timing analysis only. If two approaches cannot preserve the loop: stop.
2. **Injection:** one stage combines the ring with an injected pulse: OR for a high pulse, AND for a low one; both.
3. **Pulse made on the FPGA:** an edge from the stream firmware triggers a pulse generator (the edge AND a delayed,
   inverted copy of itself; the delay a chain of k LUT stages), so the width is k stage delays. The stage delay is
   calibrated with an inverting ring of the same stages.
4. **Clear:** a gate that forces the ring to a known idle level between trials.
5. **Control:** clear, trigger, width, polarity and readout commands arrive one bit per stepped clock cycle in a small
   synchronous command register. Only control and readout use the system clock.
6. **Lap counter:** a ripple counter of 16–24 toggle flip-flops clocked by a tap on the ring, never by the system clock;
   one rising edge = one lap; read out through the stream firmware once it has stopped changing.

## Trials
Clear, release, reset the counter, trigger one pulse, read the counter until it stops or a timeout passes; record the
final lap count and the time until it stopped. Sweep: pulse width from the shortest (k = 1) to about 20× that (log
scale, below one lap); both polarities; every ring length and placement; at least 30 repeats per condition (the spread
between trials is data). Control: trials without a pulse — the counter must stay 0; if not, report that first.

## Supply voltage: investigate, change nothing
From the schematic in `refs/pico2-ice/schematic`: can the UP5K's 1.2 V core supply or an I/O bank supply be adjusted or
current-limited without modifying the board, and what modification would it take otherwise? No hardware changes.

## Not in this phase
Temperature (removed by the user: "this does not need it initially"), new firmware, coupled rings, food signals,
current-limited supplies, a configuration "uniselector".

## Deliverables
1. This folder: HDL, constraints, build script, trial runner, README (how to reproduce); tests that run without boards.
2. `results/<date>_pulse_decay/` with `data.csv`, one row per trial: `ring_len, placement, polarity,
   pulse_width_stages, pulse_width_ns_est, trial, laps, lifetime_us, timed_out, notes`.
3. A report of one to two pages with plots (the results README; a journal entry): does an isolated pulse decay and
   die, for which polarity and widths; how the lifetime (laps, time) depends on width, ring length and placement; is
   there a threshold width between dying and persisting or growing; how much repeats vary; what changing the supply
   voltage would take; anything surprising; and a yes/no recommendation whether the decay is strong and
   condition-dependent enough to build later phases on.

## Stop and check in when
the tools cannot preserve the loop after two approaches; the control shows the ring oscillating by itself; a safety
check refuses a bitstream or a health check fails; the production firmware is not enough; a result suggests the
hardware is at risk; something the plan depends on turns out wrong.
