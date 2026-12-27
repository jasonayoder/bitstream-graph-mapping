# Plan for pulse decay, Phase 1: tune the lifetime, test its dependence on conditions, watch the pulse shrink

To be approved by the user before anything is built or any board is used (WORKLOG item 23). Phase 0
([results](../results/2026-12-22_pulse_decay/README.md)) showed: every unsustained pulse dies or fills the ring
within a few laps; compact stages take ≈ 0.3 ns per stage from a high pulse, long-wire stages give ≈ 0.17 ns; the
direction depends on the placement; repeats are almost identical. Open: can the lifetime be tuned (step 1), does it
depend on physical conditions (step 2), and how exactly does a pulse shrink (step 3)?

Everything stays within Phase 0's rules: production `clocked-digital-stream` firmware only, Verilog built with
Yosys / nextpnr / IceStorm, every bitstream through the loop check, the firmware interlock rules (S3) and the full pin
check (S4), only pin 27 driven, boards through iCEFARM, health check after every stage.

## One new design for all three steps (`pulse_ring2`)
Building the three steps into one design matters: nextpnr chooses the wires, so only conditions selected at run
time inside ONE bitstream share the same wires and can be compared exactly.

- **A ring whose mix is chosen at run time (step 1).** A base ring of compact stages plus M "detours": at a detour
  stage a 2-way selector takes the signal either straight from the previous stage (compact) or through a far-away
  buffer and back (two long wires). M = 6 select bits → 64 mixes from "all compact" to "six long-wire detours" in one
  bitstream. Phase 0's numbers put the balance near one or two long-wire stages per three compact ones, so a base
  ring of 9 compact stages with 6 detours brackets it; a first pair of builds with different detour distances
  (near: 4 tiles, far: across the die) shows which distance to use.
- **Width counters (step 3).** At the ring tap, K = 8 comparators: comparator k passes a pulse only if the ring pulse
  is wider than the delay of tap k of a delay chain (the pulse AND-ed with its own delayed copy, the same structure as
  Phase 0's pulse generator, calibrated the same way). Each comparator clocks its own 12-bit ripple counter. Because
  a pulse changes monotonically, counter k holds the lap at which the width crossed delay k: one trial gives the
  whole width-against-lap curve (8 points), for the shrinking polarity; for the growing polarity the same comparators
  watch the gap. The lap counter and ring-level bit of Phase 0 stay.
- **Aggressors (step 2).** Two banks of 16 small ring oscillators that run only when a command bit enables them: one
  bank in the tiles next to the ring, one in the far corner of the die. They drive nothing but themselves.
- **Commands and readout.** The command frame grows from 9 to 18 bits (6 mix bits, 2 aggressor enables, 1 spare);
  the readout shifts out the ring level, the 24-bit lap count and the eight 12-bit width counters (121 bits) —
  about 150 stream cycles per reading; trials take a single reading after a fixed wait, plus the "still changing"
  check of Phase 0 on the lap count.
- **Checks without a board,** as in Phase 0: every fixed cell in place after routing and the ring closed for every
  mix; S3 and S4; the event-driven simulation of the synthesized netlist with asymmetric delays (lifetime follows
  the mix; the width counters reproduce the simulated width per lap; aggressor enables reach only the aggressors).

## Step 1 — find the balance point (board I)
1. Calibrate (delay taps, lap time of every mix in lap mode) and run the no-pulse control for every mix.
2. Sweep: 64 mixes × 2 polarities × 3 pulse widths × 30 trials (≈ 11,500 trials, under an hour).
3. Zoom: the mixes on either side of the sign change get 200 trials each and a long observation (stream at 125 kHz:
   131 ms, about 10⁷ laps) to catch pulses that live very long.
- **Result:** lifetime (laps) against mix, with the trial-to-trial distribution; the width change per lap of every
  mix (from step 3's counters, which also work when the lifetime is long).
- **Success:** at least one mix whose median lifetime exceeds 1,000 laps while pulses still end; the report says how
  finely the lifetime can be set and how its spread grows near balance (the "precarious" regime the project needs).
- **If no mix comes near balance:** a second build with other detour distances (one iteration), then stop and report.

## Step 2 — dependence on conditions
With the three or four mixes nearest to balance (most sensitive) and one robust compact mix as a reference:
1. **Other boards:** the same bitstream on boards A–G (not H): 100 trials per mix and polarity. Shows how much the
   balance point moves from chip to chip.
2. **Neighbouring activity:** aggressors off / near bank on / far bank on / both, interleaved trial by trial (so
   drift cancels), 200 trials each, on board I and one other board.
3. **Time and self-heating:** the reference trials repeated every few minutes over two hours, untouched.
4. **Temperature (needs the user at the bench):** one board, continuous trials with time stamps: 10 minutes at room
   temperature, warming with a hairdryer at a distance for a few minutes, cooling for 20 minutes. The user marks the
   three phases (and gives external thermometer readings if available); the RP2350's own temperature reading is
   not recorded (lab rule: it is contaminated by FPGA activity).
- **Result:** the change of lifetime and of width change per lap with each condition, against the trial-to-trial
  spread; the answer to Phase 0's open question, whether the decay depends on conditions enough to build on.

## Step 3 — watch the pulse shrink
The width counters run in every trial of steps 1 and 2, so step 3 is mostly analysis, plus one dedicated run:
1. For the reference mix and the near-balance mixes, 500 trials per polarity and width: the width-against-lap curve
   with its spread.
2. **Questions:** is the loss per lap constant (a straight line) or does it speed up as the pulse narrows? Where is
   the minimum width a stage passes? How large is the random part per lap (from the spread of the lap at which each
   width is crossed) — the jitter that makes a balanced pulse's lifetime a random walk?
- **Not planned:** the ADC duty-cycle measurement on board I (it needs a pulse re-triggered without the stream
  firmware, and the counters give more: per lap, per trial, on every board).

## Order, effort, boards
Design, simulation and checks: about a day, no board. Then board I: step 1 (half a day with the zoom), step 3's
dedicated run (an hour), step 2 parts 2 and 3 (three hours); other boards for step 2 part 1 (an hour); the
temperature session when the user is at the bench. Deliverables as in Phase 0: code and tests in `pulse_decay/`,
a results folder with data.csv, figures and a report answering each step's questions, a journal entry.

## Stop and check in when
the loop or a detour cannot be preserved by the tools after two approaches; the control counts without a pulse; a
bitstream is refused by a safety check or a health check fails; the width counters disagree with the lap counter in
the control cases; no mix comes near balance after the second build; anything suggests risk to the hardware.

## Decisions for the user
1. Board I for steps 1 and 3, and boards A–G for the cross-board part — or keep some boards free?
2. The temperature session: when (it needs about 35 minutes of your time at the bench), and will there be an
   external thermometer?
3. Is 1,000 laps the right target for "long-lived", or should the design aim higher (more detours, finer steps)?
