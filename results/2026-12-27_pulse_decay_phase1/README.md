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

## Drift run (2026-12-27 22:10 to 2026-12-28 00:07): the balance wanders by itself, the speed does not
The user's go-ahead for the plan's "time" test. Board I, nothing touched: every 3 minutes the same block — six mixes ×
both polarities × 20 trials (18 ms observation) and each mix's lap time; 40 blocks, 9,600 pulse trials; health check
passed.

![Three panels against minutes since the start. Left, log scale: the median lifetime of a high pulse in the three mixes just below balance scatters from block to block but rises over the two hours, mix 39 from about 150 to about 400 laps, mixes 47 and 53 from about 1,000 to several thousand. Middle: the share of pulses still running after 18 ms falls in the second hour from above 90 percent to about 60 percent for mix 55 high pulses and mix 63 low pulses; mix 63 high pulses scatter around 30 percent. Right: the laps completed by running pulses change by less than 0.1 percent](drift.png)

| | First half hour | Last half hour |
|---|---|---|
| Mix 0 (reference, far from balance) | dies / fills in 2 laps, all 1,600 trials | the same |
| Mix 39, high pulse: median lifetime | 158 laps | 414 laps |
| Mix 47, high pulse: median lifetime | 1,010 laps | 3,696 laps |
| Mix 53, high pulse: median lifetime | 1,070 laps | 6,987 laps |
| Mix 55, high pulse: still running after 18 ms | 19.0 of 20 | 12.4 of 20 (the others grew until the ring was full) |
| Mix 63, low pulse: still running after 18 ms | 18.3 of 20 | 11.4 of 20 (the others died) |
| Lap time of every mix (ring oscillating) | 15.43 … 45.53 ns | unchanged within 0.04 % |
| Laps completed by a running pulse in 18 ms | 419,617 (mix 55, high) | 419,496 (−0.03 %) |

- **The balance moved, in one direction in all five mixes:** towards high pulses lasting longer / growing — below
  balance their lifetimes rose 2.6- to 6.5-fold, at balance more of them now grow until the ring is full, and past
  it more low pulses die. Most of the change came in the second hour. Block-to-block scatter is large (a factor of
  3 in the medians of 20 trials), so the trend is carried by the whole run, not by single blocks.
- **The speed did not move:** lap times and lap counts changed by 0.03 % or less. The lifetime near balance is
  therefore hundreds of times more sensitive to whatever changed than the ring's frequency is — the frequency
  would not have shown it.
- **The reference never changed:** far from balance nothing drifts (2 laps in all 1,600 trials).
- **What changed is not known:** nothing was done to the board; the run did not record room conditions (and the
  processor's own temperature reading is not used, by lab rule). Self-heating by the trials, the room cooling at
  night, or the supply are all candidates. Numbers: [`drift.md`](drift.md).
- **Follow-up, 2026-12-28 00:24 to 02:54: two boards and a pause** (user's go-ahead). The same blocks on board I and,
  with its own six mixes, on board A (not used the evening before); after 60 minutes a 30-minute pause without
  trials and with the ring held idle (between blocks it is otherwise left oscillating in lap mode), then 60 more
  minutes. Health checks passed. Figures: [board I](drift2_I.png), [board A](drift2_A.png); numbers:
  [`drift2_I.md`](drift2_I.md), [`drift2_A.md`](drift2_A.md).
    - **Board I carried on where it had stopped,** 17 minutes after the first run: mix 47's median lifetime went
      from about 2,400 laps (first half hour) to 5,100 (last), mix 53's from 3,400 to 12,600; of mix 55's high
      pulses 15 of 20 still ran in the first half hour and 9 to 10 of 20 from the second half hour on, where it
      stayed. Over both runs (five hours) mix 47 rose about 5-fold and mix 53 about 13-fold.
    - **The pause reversed nothing.** In the half hour after it, lifetimes and shares were where they had been
      before it or further along (mix 47 on board I: 3,300 laps before, 5,000 after; mix 51 on board A: 115 before,
      175 after). So the ring's own activity is not what moves the balance, at least not in a way that half an
      hour of rest undoes.
    - **Board A drifted too, less:** mix 51's median lifetime from 135 to 280 laps and its share of pulses over
      1,000 laps from 6 % to 19 %, mix 52's from about 12,000 to 31,000 laps; of mix 61's low pulses 95 % still
      ran in the first half hour and 67 % in the last. Its mix 42 (further from balance) stayed at 36–40 laps, the
      reference at 2–3.
    - **Speed again unchanged** on both boards (lap times and lap counts within 0.05 %, one mix 0.14 %).
    - **Reading:** two boards, one of them fresh, moving over the same hours, and no recovery after a rest, point
      to something the boards share — the room (22:00 to 03:00, presumably cooling) or the common supply — rather
      than to heating by the experiment itself. That is an inference: nothing outside the chips was measured. A
      run across a day, or the postponed temperature session with a thermometer, would settle it.
- A side observation: in lap mode the ring often ran on its third harmonic (three edges circulating, exactly a
  third of the lap time) when the trial before had left it oscillating; the analysis uses only the fundamental.


## 24 hours on all eight boards (2026-12-28 05:02 to 2026-12-29 05:02): a one-way drift, not a day cycle
The user's go-ahead ("Do #1 on all the boards"). Every board: the reference mix 0 and five mixes near its own
balance, both polarities × 20 trials every 10 minutes (144 blocks, 34,560 trials per board; 18 ms observation); all
runs complete, all eight health checks passed. To compare boards with different mixes, each trial gets a **balance
score** (how far its outcome is towards "high pulses win": a high pulse that dies early scores low, one that still
runs scores 6, one that fills the ring scores high; low pulses mirrored) and each board a **balance index** (the mean
of its sensitive series, each standardised over the run) — definitions in `pulse_decay/analyze_day.py`.

![Nine panels. Eight show one board's balance index against clock time over the 24 hours, as blocks and hourly means: on boards A, B, D, E, F, G and I it climbs from about minus 1.5 to about plus 1, fastest in the first four hours after the start at 05:02, nearly flat from about 10:00 to 18:00, rising again in the evening between about 18:30 and 22:00, then roughly flat; board C wanders around zero without a trend. The ninth panel shows board I's median lifetime of a high pulse in mixes 47 and 53 over all three drift runs, log scale: from about 1,000 laps on the evening of December 27 to the ceiling of the 18-millisecond observation, about 430,000 laps, a day and a half later](day.png)

- **No day cycle and no return.** On seven of the eight boards the balance moved one way for the whole 24 hours,
  towards high pulses lasting longer; every one of their 48 sensitive series ended higher than it started
  ([`day.md`](day.md)). After 24 hours no board was back where it began.
- **It is large.** Board I, high pulses, first four hours → last four hours: mix 39 median lifetime 1,700 → 27,000
  laps; mix 47 from 2 % still running after 18 ms to 53 %; mix 53 from 14 % to 64 %; mix 55 from 42 % running to
  25 % (the rest fill the ring). Together with the two earlier runs, mix 53 went from about 1,000 laps on the
  evening of 12-27 to "mostly still running" (more than 430,000 laps) 31 hours later: the balance point moved by
  about one mix step — mix 53 now behaves as mix 55 did, mix 39 as mix 47 did.
- **The boards move together in time.** The seven boards share the shape: a fast rise in the first hours (05:00
  to 09:00), a plateau through the working day (about 10:00 to 18:00), another rise in the evening (about 18:30 to
  22:00), then little change. With each board's straight-line trend removed, the hourly values of those seven
  boards still correlate positively in 20 of 21 pairs (0.03 to 0.69). Boards that share the times of their steps
  share a cause outside the chip.
- **Board C does not take part:** no trend (3 of its 6 sensitive series up, 3 down), and its pulses became 0.05 %
  slower while those of the other boards became 0.04–0.09 % faster (board I: unchanged). C is the board that is
  also abnormal in small loops.
- **Far from balance nothing moves:** the reference mix gave the same 2–3 laps in all 5,760 trials per board
  (at most a one-lap difference on boards A and C).
- **Reading.** The day-cycle idea is not confirmed in its simple form — nothing swings back — but the drift
  proceeds in steps at times of day that the boards share, during the night and evening and not during the day.
  That fits a room that got colder step by step over these days (the building over the holidays) better than
  anything inside the chips; ageing of the chips under use is not excluded for the steady part. Still an
  inference: no thermometer was read. The speed changed by less than 0.1 % throughout, so a ring oscillator's
  frequency would have shown almost nothing of this.

**Conclusion.** The ring is tunable from "dies in two laps" to "runs for millions", and around the balance point it
is exactly as sensitive as the project hoped: which mixes hold a pulse differs from chip to chip, shifts with
activity elsewhere on the chip and over time, and just short of balance the same pulse may live 30 laps or 30,000.
The surprise is that balance is not a knife edge but a regime in which pulses stabilise their own width. Limits: one
bitstream (another routing would shift everything); the comparator delays are estimates (±1 ns); the longest
observation the firmware allows is 125 ms, so "persists" means "at least 3 million laps"; aggressor and time effects
are from one board; the cause of the drift is not established (shared by seven boards in its timing; no room measurement); temperature and supply voltage are still untested. Full story:
[journal 39](../../docs/history/39_PULSE_DECAY_PHASE1.md).

## Files
| File | What |
|---|---|
| `phase1.png` | the figure: lifetime against mix on board I; fate of a high pulse in every mix on every board |
| `summary.md` | per mix: lap time, fate and laps; the zoom and long observations; the aggressor test; the boards |
| `trials_board_<X>.jsonl.gz` | every trial of every stage (readings, lap counts, ring levels, the eight width counters) |
| `drift.png`, `drift.md` | the drift run: figure and per-mix numbers by quarter of the run (`pulse_decay/analyze_drift.py`) |
| `trials_drift_board_I.jsonl.gz` | every trial of the drift run |
| `drift2_I.*`, `drift2_A.*`, `trials_drift2_board_<X>.jsonl.gz` | the follow-up drift run on boards I and A with a 30-minute pause (shaded in the figures) |
| `day.png`, `day.md`, `trials_day_board_<X>.jsonl.gz` | the 24-hour drift run on all eight boards (`pulse_decay/analyze_day.py`) |
| `manifest.json` | the bitstreams built and checked (`p1a` was used) |
