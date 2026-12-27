# Pulse decay, Phase 1: a tunable ring — from pulses that die in two laps to pulses that run for millions (2026-12-27)

**Question.** Phase 0 ([results](../2026-12-22_pulse_decay/README.md)) showed that an unsustained pulse always runs
down, in a direction set by the placement. The user asked for a plan and then data on three steps (WORKLOG item 23):
(1) can the lifetime be tuned by mixing compact and long-wire stages, (2) does it depend on physical conditions,
(3) how does the pulse's width change lap by lap? (The temperature session of step 2 is postponed by the user; no
lifetime target was fixed: "lets get data first".)

**Setup.** One bitstream (`p1a`, `pulse_decay/design2.py`; Yosys / nextpnr / IceStorm; loop check, firmware interlock
rules and full pin check passed) on the production `clocked-digital-stream` firmware. A ring of 9 compact stages; six
of them can each be switched, at run time, to take the signal through a far-away buffer and back (a "detour": two
long wires and one more lookup table) — 64 mixes with lap times from 15.4 to 45.5 ns. Eight width comparators at
the ring tap, each with its own counter (the laps in which the pulse was wider than 1.6 … 16 ns); two banks of 16
small oscillators ("aggressors", beside the ring and in the far corner) that can be switched on. Board I:
calibration, a no-pulse control (640 of 640 trials at zero in every mix), a sweep (64 mixes × 2 polarities × 3
widths × 30 trials = 11,520), a zoom on ten mixes with 18 ms of observation, a long observation (125 ms, the
firmware's maximum), and the aggressor test (seven mixes × four conditions × 40, interleaved). Boards A–G: the same
bitstream, calibration, control (640 of 640 each) and a sweep with 5 repeats. Every health check passed.

## Result
![Left, board I: laps until the pulse ended against the lap time of the mix, log scale. From the all-compact ring at 15 ns up to about 37 ns, high pulses die and low pulses grow until the ring is full, in 2 to about 100 laps, rising steadily with the number of detours. Between 38 and 43 ns several mixes have pulses still running at the last reading. At the longest lap the roles flip. Right: for each of the eight boards a strip of the 64 mixes coloured by the fate of a high pulse: died in the short mixes, a band of still-running mixes, then grew-until-full; the band sits at different mixes on every board, earliest on boards C and G, latest on board E](phase1.png)

**Step 1 — the lifetime can be tuned over six orders of magnitude.**
- Each detour that is switched in moves the ring towards balance: lifetimes rise smoothly from 2 laps (all
  compact) to about 100 laps, then jump: in mixes 54, 55 and 62 pulses of **both** polarities were still running
  after 125 ms — about **3 million laps** — in every trial but one; at mix 63 the direction has flipped (high pulses
  grow, low pulses die).
- Just below that, the "precarious" mixes (39, 47, 53): most pulses die within 30–90 laps, but a few of the same
  pulses live for thousands (longest 3,586, 11,235 and 31,096 laps): the lifetime becomes a lottery.

**Step 3 — near balance the pulse holds a width.** The width counters show that the long runners are not pulses
that happen to shrink very slowly: in mix 54 a medium pulse sits at the 8.4 ns comparator for the whole observation
(wider than it in 44 % of the laps), a narrow one stays between 1.6 and 3.2 ns, and a wide one slides down from
above 16 ns towards 8 ns at about 1.6 picoseconds per lap. Far from balance a pulse loses a fixed amount per lap
(Phase 0: 0.3 ns per stage); at balance that term cancels and a much weaker, width-dependent effect decides — and
it can hold a pulse.

**Step 2 — the balance depends on the chip and on neighbouring activity.**
- **Other boards:** every board has a band of mixes with persisting pulses, but at different mixes — on boards C
  and G already with about half the detours, on board E only at mix 62, on board A in eleven mixes. The same
  bitstream is balanced differently on every chip.
- **Neighbouring activity:** with the aggressors on, running pulses complete 0.18–0.20 % fewer laps in the same time
  (near bank about −0.11 %, far bank −0.05 %): the stages slow down a little. In the precarious mixes 47 and 53 the
  bank beside the ring removes the long-lived pulses: 11 of 160 trials lived longer than 200 laps with it off, 0 of
  160 with it on; the median lifetime hardly moves.
- **Time:** mix 63 changed its typical behaviour between two runs an hour apart on board I (mostly growing, then
  mostly running), with nothing changed on purpose.

All numbers: [`summary.md`](summary.md).

**Conclusion.** The ring is tunable from "dies in two laps" to "runs for millions", and around the balance point it
is exactly as sensitive as the project hoped: which mixes hold a pulse differs from chip to chip, shifts with
activity elsewhere on the chip and over time, and just short of balance the same pulse may live 30 laps or 30,000.
The surprise is that balance is not a knife edge but a regime in which pulses stabilise their own width. Limits: one
bitstream (another routing would shift everything); the comparator delays are estimates (±1 ns); the longest
observation the firmware allows is 125 ms, so "persists" means "at least 3 million laps"; aggressor and time effects
are from one board; temperature and supply voltage are still untested. Full story:
[journal 39](../../docs/history/39_PULSE_DECAY_PHASE1.md).

## Files
| File | What |
|---|---|
| `phase1.png` | the figure: lifetime against mix on board I; fate of a high pulse in every mix on every board |
| `summary.md` | per mix: lap time, fate and laps; the zoom and long observations; the aggressor test; the boards |
| `trials_board_<X>.jsonl.gz` | every trial of every stage (readings, lap counts, ring levels, the eight width counters) |
| `manifest.json` | the bitstreams built and checked (`p1a` was used) |
