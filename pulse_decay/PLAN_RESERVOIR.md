# Plan: can the pulse ring work as a reservoir? A feasibility probe on one board (WORKLOG item 26)

**Status: plan and code ready, checked in simulation; no board used. Waiting for the user's go-ahead and the choice of
when to take the board (see "Which board, and what it costs").**

## Question
The user's idea (2026-12-30): use the fabric for reservoir computing. Is it "even remotely feasible" to build
networks with the echo state property and to read them out? This probe asks the three questions that decide it, on
the simplest candidate we already understand — the Phase 1 pulse ring:
1. **Repeatability:** does the same input sequence give the same response every time?
2. **Echo state property:** does the response forget a different past (and how fast), so that the state is a
   function of the recent input only?
3. **Useful memory and nonlinearity:** can a trained linear readout recall earlier inputs, and solve tasks that no
   linear function of the present input can (XOR of two earlier inputs, parity of three)?

This is a probe of feasibility, not a reservoir computer: one ring, one board, binary input and features.

## The design (`design3.py`, variant `r1`; built and checked)
The Phase 1 ring (9 stages, six switchable long-wire detours, the same logic cells) with a new front and back end:
- **Input:** after a start command the design is in run mode; every stream cycle (1 µs at the firmware's 1 MHz) is
  one input step; a 1 injects one pulse, a 0 nothing.
- **State read out every step:** ten one-bit features of the pulses that circulated during the step — eight
  "a pulse wider than threshold k passed" flags (the pulse-width thermometer of Phase 1), "any pulse passed", and
  the ring's level. One feature per run: the runner replays the same input ten times, once per feature (which is
  only meaningful if the response is repeatable — question 1 checks exactly that).
- **The reservoir's "states"** are mixes: Phase 1 showed that the mix sets the memory of a pulse from 2 laps to
  millions. The probe drives up to eight mixes with memories from about 1 to about 100 steps in parallel (same
  input) and gives the readout all of their features: a reservoir of eight sub-reservoirs with different time
  constants, 80 features.
- **Found in simulation before any board time:** injecting with OR (as in Phases 0 and 1) makes a driven ring fill
  up and latch full for ever. The design therefore injects with XOR: an input onto a pulse or a full ring cuts a gap,
  and below balance gaps grow, so the ring drains back to idle. A simulation test guards this.
- Checks passed: the fixed cells are in place and the ring is closed through every detour, the firmware interlock
  rules, the full pin check (the design drives only pin 27); five simulation tests (input and feature timing, memory
  follows the ring, no latching). Firmware, worker image and safety code are unchanged.

## The run (`reservoir.py`; about 30 minutes of board time)
1. **Impulse:** one pulse, then 600 silent steps, in all 64 mixes and both polarities, three repeats: the memory
   length of every mix on this bitstream and board, and how the pulse ends. The runner then chooses up to eight
   states whose pulses die, with memory lengths near 1, 2, 4, … 128 steps (`choice.json`).
2. **Drive**, at two input densities (half of the steps a pulse; a fifth): two random inputs of 2,300 steps that
   differ in their first 300 steps and are identical afterwards; the first is run four times, the second twice;
   every chosen state, every feature (960 streams in all).
3. Health check.

## The analysis (`analyze_reservoir.py`)
- Memory length per mix (figure and table).
- Repeatability: per state and feature, the share of steps in which repeats disagree.
- Echo state property: the share of features that differ between the two inputs, against the steps since they
  became identical; it must fall to the repeat-to-repeat level; the step at which it does is the forgetting time.
- Readout: ridge regression on the 80 features, trained on one repeat and the first 60 % of the steps, tested on
  **another** repeat and the last 40 % (so noise between repeats counts against it): the memory curve (recall of
  the input k steps back, r²), the memory capacity (their sum), XOR and parity-3 accuracy — each beside a baseline
  that gets the true last nine inputs (a perfect linear memory without nonlinearity).

**What would count as "feasible":** repeats disagree in few per cent of the steps at most; the two-input difference
falls to that level; memory capacity clearly above 1 (more than the present input); XOR clearly above the linear
baseline (which cannot do it). **What would count against:** a response that is a lottery (as near balance in
Phase 1), a ring that latches or goes silent under drive, or a readout no better than the present input.

## Which board, and what it costs
All eight boards are in items 24 and 25 until 2027-01-02 20:45. One board can be taken out with little loss — **board
C**: it is the abnormal board (no drift in the 24-hour run, reported separately in both items), so its data are the
least needed. Two ways:

| | When | What is lost |
|---|---|---|
| **A (recommended)** | 2026-12-31 20:40, when C's item 24 run ends by itself | only C's recovery arm in item 25 (C would be reported separately anyway); item 24 complete |
| B | now | additionally C's last 44 hours in item 24's heavy group (leaving board G as the only heavy board that started late) |

In both cases C returns to item 25's recovery arm after the 30 minutes if wanted (its record then has a gap).
A caveat for either: C is the abnormal board — if its ring shows no usable range of memory lengths with this
bitstream, the probe is repeated on a normal board after 2027-01-02 instead of being forced.

## Deliverables
`results/<date>_pulse_ring_reservoir/` (README, figure, summary, data), a journal entry, WORKLOG item 26.
