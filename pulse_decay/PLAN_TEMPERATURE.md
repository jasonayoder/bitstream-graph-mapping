# Plan: does the pulse ring's balance drift because the boards warm up with use? (WORKLOG item 24)

**Status: approved by the user on 2026-12-29 ("1 yes / 2 yes / 3 run directly after, GO!"); progress in WORKLOG item 24.**

## The question and the user's hypothesis
The 24-hour run ([results](../results/2026-12-27_pulse_decay_phase1/README.md), section "24 hours on all eight
boards") showed the ring's balance drifting one way on seven boards. The user's hypothesis: **the boards warm up with
use**, and the balance follows the temperature. The user proposes to check it with the thermometer on the board (the
temperature sensor inside the RP2350), read only at moments when no circuit is running.

What the earlier data say about it (to be honest about the starting point):
- **For it:** on every drifting board the fastest change came in the first four hours after the start.
- **Against a simple warm-up:** half an hour of rest reversed nothing; the drift went on for 31 hours (a small board
  reaches thermal equilibrium within minutes to tens of minutes); the boards were nearly flat from 10:00 to 18:00
  while in continuous use, and stepped at the same clock times.
- Neither is decisive, because all boards always started together and no temperature was read. This plan removes
  both gaps.

## The thermometer and the lab rule (needs the user's explicit approval)
Binding rule today (`docs/guide/operations.md`, "Die temperature is NOT recorded"): the RP2350's temperature reading
is never recorded, because it is falsified by FPGA activity (a 17 MHz oscillator made it read 1–5 °C instead of
27.5 °C). The same rule states when the reading is valid: **with a quiet FPGA** (constant circuits read 27.5–27.8 °C,
spread 0.1 °C).

The pulse-ring design can make the FPGA completely quiet on command, and the production `clocked-digital-stream`
firmware takes its reading after the stepped clock has stopped. So a valid reading needs **no firmware change**:
- **Quiet read** = a short stream whose last frame clears the ring (no pulse, lap mode off, calibration off, both
  aggressor banks off). When the stream ends the clock stops, nothing in the FPGA toggles, and the firmware samples
  the sensor (32 conversions averaged).
- **Proposed exception to the rule, exactly this narrow:** only readings from quiet reads of the pulse-ring design,
  taken by `pulse_decay/trial2.py`, are recorded, under the name `quiet_temp_c`. The reading on every other result
  line (trials, evolved circuits, every other tool) stays unrecorded as before. The exception is written into
  `docs/guide/operations.md`, `lab/yatima/README.md` and the backend's docstring, with the validation below as its
  justification. It only takes effect if stage 0 passes.
- **What the reading is:** the temperature of the RP2350 chip, a few millimetres from the FPGA on the same board —
  not the FPGA's own. Its absolute value is uncalibrated (several °C chip to chip); **changes** of a few tenths of a
  degree are what will be used.

(The user wrote "in the dosage way that guarantees correct temps". Read here as: in a controlled way that guarantees
a valid reading — the quiet read — and, in stage 1, with controlled doses of use. To be corrected if something else
was meant.)

## Stage 0 — is the quiet read trustworthy? (about 40 minutes, boards I and A)
1. **Repeatability:** 100 quiet reads, one every 5 s. Pass: spread (standard deviation) ≤ 0.3 °C, no jumps.
2. **Contamination shown and avoided:** interleaved reads in four states — quiet; ring oscillating (lap mode); a
   pulse circulating; both aggressor banks on (32 oscillators) — 40 each. Expected: the active states read
   differently (that is the known contamination; these readings are used only for this comparison); the quiet reads
   between them stay where they were.
3. **No after-effect:** a quiet read immediately after 5 s of aggressors on against one after 5 s of quiet, 40
   pairs. Pass: mean difference ≤ 0.2 °C (a real warming by 5 s of activity would be far smaller than the
   contamination; if a difference appears, the test is repeated with 1 s and 20 s to tell warming, which grows with
   the time, from an electrical after-effect, which does not).
- **If stage 0 fails:** stop, report; no exception to the rule; the alternative is an external thermometer.

## Stage 1 — warm-up with use, tested by start time and by dose (60 hours, all eight boards)
All boards rest first (they have been idle since 2026-12-29 05:05). Then the 24-hour protocol again (same bitstream
`p1a`, per board the same six mixes, a block of 240 trials every 10 minutes) with three additions:
- **A quiet read at the start and at the end of every block**, and one in the middle of every gap.
- **Two start times:** group 1 starts at T0 and runs 48 hours; group 2 stays unused for 12 more hours, starts at
  T0 + 12 h and runs 48 hours. This separates "hours since the board started working" from "time of day".
- **Two doses of use between blocks:** light = everything quiet between blocks; heavy = the ring oscillating and
  both aggressor banks on between blocks (about 70 logic cells toggling at 10 to 100 MHz, continuously). Blocks
  themselves are identical.

| | Light use | Heavy use |
|---|---|---|
| **Group 1 (starts T0)** | boards A, D | boards I, F |
| **Group 2 (starts T0 + 12 h)** | boards B, E | boards G, C |

(Board C showed no drift before and is abnormal in small loops; it is kept as the eighth board and reported
separately.)

**What each explanation predicts:**

| | Balance index follows | Quiet temperature | Heavy against light | Group 2 against group 1 |
|---|---|---|---|---|
| Warm-up with use (user's hypothesis) | hours since start, levelling off | rises after the start, by more on heavy boards | heavy drifts further and reads warmer | same curve, 12 hours later |
| The room | time of day, same in both groups | moves together on all boards, whatever they do | no difference | same curve at the same clock time |
| Ageing under use | cumulative hours of use, no levelling | no matching change | heavy drifts further without being warmer | same curve, 12 hours later |

**Analysis:** per board the balance index (as in `analyze_day.py`) and the quiet temperature against both clocks;
the index against the temperature (one line per board; if temperature is the cause, all boards fall on parallel
lines whatever the time, dose and group); the size of the temperature change that corresponds to one mix step.

**Deliverables:** `results/<date>_pulse_ring_temperature/` (report, figures, data), journal entry, the rule's
exception documented (or withdrawn), WORKLOG item 24.

## What is changed and what is not
- **Changed:** `pulse_decay/trial2.py` (the quiet read; the dose between blocks; a delayed start), a new analysis
  script, the three documentation places of the rule. One new simulation test (the quiet frame leaves the ring and
  the aggressors static).
- **Not changed:** firmware and worker image; the bitstream (`p1a`, already checked: loop check, firmware
  interlock rules, full pin check); the safety code; the general backend (it keeps dropping the temperature field).
- **Boards:** all eight busy for 60 hours; health check on every board at the end.

## Decisions for the user
1. **The exception to the temperature rule** as worded above (takes effect only if stage 0 passes) — approve?
2. **The dose arms** (light / heavy) in addition to the two start times — include them (recommended: they test the
   hypothesis most directly), or keep every board on the earlier protocol?
3. **Start:** stage 0 right after approval, stage 1 directly after it if stage 0 passes (recommended), or stop for
   a look at stage 0 first?
