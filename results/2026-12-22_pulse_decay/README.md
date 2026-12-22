# Pulse-decay test (Phase 0): does a pulse circulating in unclocked logic run down? (2026-12-22)

**Question.** First experiment of the user's mortal-computing project (WORKLOG item 21; Beer & Di Paolo 2023): a
pattern of pulses circulating in unclocked logic is to be the "organism". That only makes sense if a pulse injected
into a ring of non-inverting lookup-table stages physically runs down when nothing sustains it, and if how fast it
does depends on physical conditions. Does that happen on the iCE40UP5K, and how? (Task as agreed:
[`pulse_decay/TASK.md`](../../pulse_decay/TASK.md); temperature was taken out of this phase by the user.)

**Setup.** Board I through iCEFARM, production `clocked-digital-stream` firmware (1 MHz stream), bitstreams built
from Verilog with Yosys / nextpnr / IceStorm (`pulse_decay/`), every one passing the loop check, the firmware
interlock rules (S3) and the full pin check (S4); health check passed after every stage. Six rings: 3, 5, 9, 17, 33
stages placed compactly (consecutive logic cells), and 9 stages spread over the die (long wires). One bitstream per
ring; pulse width (8 steps: the delay of 1, 2, 3, 4, 6, 9, 14, 20 lookup-table stages) and polarity (a high pulse on
an idle-low ring, or a low pulse on an idle-high ring) are chosen at run time, so all conditions of a ring use the
identical cells and wires. A 24-bit ripple counter clocked by the ring itself counts laps; the readout also carries
the ring's level, which tells a pulse that **died** (ring idle again) from one that **grew until it filled the ring**
(the counter stops in both cases). Lap times are measured on the same rings (lap mode: the ring oscillates with a
period of two laps), pulse widths are estimated from a calibration of the delay chain. 2,880 sweep trials (30 per
condition, random order), 360 control trials, 144 calibration and 60 lap-time trials.

## Result
![Six panels, one per ring: laps until the count stopped against the injected pulse width in nanoseconds, for high pulses (filled circles) and low pulses (open squares), coloured by fate. In the five compact rings high pulses die after 1 to 5 laps, more laps for wider pulses, until the width reaches one lap, from where they fill the ring at once; low pulses grow until the ring is full, in 0 to 5 laps, fewer for wider pulses. In the spread-out 9-stage ring the roles are reversed and slower: low pulses die after 1 to 23 laps, high pulses grow until the ring is full after 3 to 25 laps](pulse_decay.png)

| Ring | Lap time | High pulse | Low pulse | Width change per stage |
|---|---|---|---|---|
| 3 stages, compact | 5.4 ns | dies in 1–3 laps | grows, full in 1–3 laps | 0.3–0.4 ns (16–21 % of the stage delay) |
| 5 stages, compact | 8.9 ns | dies in 1–5 laps | grows, full in 1–4 laps | 0.3–0.4 ns |
| 9 stages, compact | 15.2 ns | dies in 1–4 laps | grows, full in 1–4 laps | 0.3–0.4 ns |
| 17 stages, compact | 29.8 ns | dies in 1–5 laps | grows, full in 2–5 laps | 0.26–0.30 ns |
| 33 stages, compact | 56.4 ns | dies in 1–4 laps | grows, full in 1–5 laps | 0.27 ns (16 %) |
| 9 stages, spread | 42.6 ns | **grows**, full in 3–25 laps | **dies** in 1–23 laps | 0.17 ns (4 %), opposite sign |

All conditions, estimates and fits: [`summary.md`](summary.md); every trial: [`data.csv`](data.csv).

**Answers to the task's questions.**
- **Does an isolated pulse decay and die out?** Yes. In every ring one polarity shrinks on every lap and dies, the
  other grows until it fills the ring; no pulse of any width or polarity persisted (0 of 2,880 trials were still
  running at the first reading, 11 µs after the trigger). In compact rings the high pulse dies; in the spread-out
  ring the low pulse does.
- **How does the lifetime depend on width, length and placement?** Lifetime in laps rises in proportion to the pulse
  width (a pulse loses a fixed amount per lap): about 0.3 ns per compact stage — 0.9 ns per lap in the 3-stage ring,
  9 ns per lap in the 33-stage ring — so a pulse lives a few laps (5–230 ns in time) whatever the ring length: longer
  rings hold wider pulses but take more from them per lap. Placement changes both the size and the **sign**: with long
  wires the change is 0.17 ns per stage in the other direction, and pulses live up to 25 laps (about 1 µs).
  Temperature was not part of this phase.
- **Is there a threshold width?** Not between dying and persisting — nothing persists. There are two other
  thresholds: a pulse narrower than about one to three stage delays is swallowed before completing a lap (compact
  rings of 9 stages and more), and a pulse of the shrinking polarity wider than one lap fills the ring at once.
- **How much do repeats vary?** Very little: in 80 of 96 conditions all 30 trials gave the same lap count and fate;
  the others differ by one lap (two in a few spread-ring conditions). No condition mixed fates.
- **Supply voltage** (desk study, schematic `refs/pico2-ice/schematic/pico2-ice-Rev2.pdf`, sheet revision 0.2; no
  hardware touched): nothing is adjustable as built — the 3.3 V and the 1.2 V core supply come from fixed-output
  regulators (U9, U1: NCP115 3.3 V and 1.2 V). The board provides three solder jumpers that are closed by default and
  meant to be cut: **SJ4** in the core supply (labelled "Core current measurement": cut it to insert an ammeter, a
  series resistor / current limit, or to feed the core from an external adjustable supply; the PLL supply branches off
  before it), **SJ5** for I/O bank 2 (cut it and supply 1.8–3.3 V on `VIO_BANK_2`; the pins used here, 26, 27 and 35,
  are in bank 0, not bank 2) and **SJ6** between +3V3 and +3V3_FPGA (cut it to power all of the FPGA — banks 0 and 1,
  and the 1.2 V regulator's input — from outside). So changing the core voltage needs one cut jumper and an external
  supply or resistor on SJ4's pads; the core's allowed range must be taken from the iCE40 UltraPlus data sheet before
  anything is changed.
- **Surprising:** (1) the direction of the decay depends on the placement — compact stages delay rising edges more
  than falling ones, long wires the reverse; (2) the effect is large (a sixth of a stage delay per stage) and almost
  perfectly repeatable; (3) no ring oscillated or counted by itself in 360 control trials; (4) the long delay chain
  sometimes oscillated on a harmonic (three or five waves at once) during calibration.
- **Recommendation: yes, with one caveat.** The physical run-down is real, strong and clean enough to build on:
  every pulse ends, deterministically, within nanoseconds to a microsecond, and its direction and rate are set by
  the physical layout — which also gives a design handle: mixing compact and long-wire stages should bring the two
  opposite effects close to balance and stretch lifetimes from a few laps towards many. The caveat: dependence on
  operating conditions (temperature, supply voltage) is not shown yet — this phase measured one board at room
  conditions, and the decay looked the same in every repeat, so the later phases' "depends on physical conditions"
  still needs the temperature comparison and, with the SJ4 jumper cut, a supply-voltage sweep.

**Conclusion and limits.** An unsustained pulse on this FPGA is mortal by construction of the chip: unequal rise and
fall delays erode one polarity and inflate the other. One board (I), one build per ring (nextpnr chose the wires;
another routing would shift the numbers), pulse widths estimated to about ±1 ns, lifetimes in time derived from lap
counts (the stream firmware resolves only 36 µs). An earlier build of the same rings (before lap mode was added, so
with different wires) gave the same pattern. Full story: [journal 37](../../docs/history/37_PULSE_DECAY.md).

## Files
| File | What |
|---|---|
| `pulse_decay.png` | the figure: laps against pulse width, per ring and polarity |
| `summary.md` | lap times, width calibration, fate and laps of all 96 conditions, width change per lap and stage |
| `data.csv` | one row per sweep trial: ring_len, placement, polarity, pulse_width_stages, pulse_width_ns_est, trial, laps, fate, lifetime_ns_est, lifetime_us (upper bound), timed_out, lap_ns, notes |
| `trials.jsonl` | every trial of every stage (lap, cal, control, sweep) with its raw readings |
| `manifest.json` | the six bitstreams used: size, SHA-256, checks passed |
