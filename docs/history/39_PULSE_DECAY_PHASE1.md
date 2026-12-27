# 39 Pulse decay, Phase 1: a tunable ring, self-held pulses, and a balance that depends on the chip (2026-12-27)

WORKLOG item 23, after Phase 0 ([journal 37](37_PULSE_DECAY.md)). The user asked for next steps, then "Make a plan for
step 1,2, and 3" (`pulse_decay/PLAN_PHASE1.md`), and answered its decisions: all boards may be used; no temperature
session for now; no lifetime target — "lets get data first". Results:
[`results/2026-12-27_pulse_decay_phase1/`](../../results/2026-12-27_pulse_decay_phase1/README.md).

## What was built (`pulse_decay/design2.py`, `frames2.py`, `trial2.py`, `analyze2.py`)
One bitstream for all three steps, because only run-time choices share the same wires: a 9-stage ring with six
switchable detours (64 mixes), eight width comparators with counters, calibration modes for both delay chains and the
lap time, two aggressor banks; an 18-bit command frame and a 153-bit readout. Checks: 167 fixed cells in place and the
ring closed through every detour, S3, S4; three more simulation tests. Found in simulation: a comparator whose delay
is near the lap time catches the next lap's pulse — the eight delays were shortened to 1–8 stages.

## Results (board I unless noted; all health checks passed)
- Control: 640 of 640 trials at zero in every mix, on all eight boards.
- Lap time is additive in the detours (15.4 → 45.5 ns; +3.1 … +10.1 ns per detour).
- Lifetime rises from 2 laps to ~100 with the detours, then pulses of both polarities run for the firmware's whole
  125 ms (≈ 3 million laps) in mixes 54, 55, 62; at mix 63 the direction has flipped.
- Precarious mixes (39, 47, 53): median 30–90 laps, single pulses up to 31,096.
- Width counters: persisting pulses hold a width (e.g. at the 8.4 ns comparator in mix 54; a wide pulse approaches at
  ≈ 1.6 ps per lap); initial width matters (a narrow pulse stays narrow).
- Aggressors: −0.18 … −0.20 % lap rate with both banks on; in mixes 47 and 53 the near bank removes the long-lived
  tail (11 of 160 trials > 200 laps without it, 0 of 160 with it).
- Boards A–G: the band of persisting mixes sits elsewhere on every board (C and G earliest, E only at mix 62).

## What it means
Balance is a regime, not a knife edge: the fixed loss per lap cancels and a weak width-dependent effect holds the
pulse. Around it the system is sensitive to the chip, to neighbouring activity and to time — the dependence on
conditions Phase 0 could not show. Open: temperature and supply voltage; a firmware-independent way to watch a pulse
longer than 125 ms; whether the held width can be used (a "food" input) — the later phases.
