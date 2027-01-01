# Does the pulse ring's balance drift because the boards warm up with use? Use moves it, but not through the temperature (2026-12-31)

**Question.** The ring's balance drifted one way for 31 hours
([Phase 1](../2026-12-27_pulse_decay_phase1/README.md)). The user's hypothesis (WORKLOG item 24): "they warm up with
use", to be checked with the board's own thermometer read at moments when it is valid. Plan:
[`pulse_decay/PLAN_TEMPERATURE.md`](../../pulse_decay/PLAN_TEMPERATURE.md) — three explanations (warm-up with use, the
room, ageing under use) set against each other by two start times and two doses of use.

**Setup.** Bitstream `p1a` (Phase 1's ring with 64 run-time mixes), production `clocked-digital-stream` firmware,
iCEFARM. **The thermometer:** the RP2350's temperature sensor, which lab rules forbid recording because FPGA activity
falsifies it — except, since this work, the *quiet read* (`docs/guide/operations.md`): a stream that ends with the
ring cleared and everything off, after which the firmware samples the sensor. Stage 0 (boards I and A, 2026-12-29)
validated it: 100 quiet reads spread by 0.14 and 0.10 °C; a read after 5 s of heavy activity differs from one after
5 s of quiet by +0.01 and −0.02 °C. **Stage 1:** per board the 24-hour protocol of Phase 1 (its own six mixes, 240
trials every 10 minutes) for 48 hours, quiet reads at the start and end of every block and in mid-gap, and between
blocks either **light use** (everything quiet) or **heavy use** (the ring oscillating and 32 more oscillators
running). Group 1 (A, D light; I, F heavy) started 2026-12-29 08:33; group 2 (B, E light; G, C heavy) 12 hours later.
Seven boards completed all 288 blocks with passed health checks; board C was taken out after 164 blocks (27 hours)
for other work and is reported separately. The **balance score** of a board: mean over its sensitive series of the
trial score of Phase 1 (higher = further towards "high pulses win"), not standardised.

## Result
![Three panels, lines coloured by dose, dashed for the boards that started 12 hours later. Left, the change of the balance score since each board's first hour against hours since its start: the three heavily used boards rise steadily over 48 hours, by 0.7, 1.0 and 1.5; the four lightly used ones stay within a quarter of zero, except board E, which rises by 0.5 in its first hours and then stays. Middle, the change of the quiet temperature since the first reading: the heavy boards jump by 1.2 to 2 degrees within the first half hour and the light ones by 0.3 to 0.7, then all wander together by about plus or minus 0.7 degrees with a daily rhythm. Right, the same score changes against the clock: the late group's heavy board starts to rise when it starts, not when the first group does](warm.png)

| Board | Use | Temperature: first read → after 30 min → hours 6–48 | Balance score: first hour → last 4 hours | Change | Score per °C, room's ups and downs only |
|---|---|---|---|---|---|
| A | light | 29.9 → 30.2 → 29.7 °C | 5.11 → 4.82 | −0.29 | +0.19 |
| D | light | 31.4 → 31.9 → 31.6 °C | 5.90 → 5.81 | −0.09 | +0.22 |
| B (late) | light | 28.9 → 29.6 → 29.6 °C | 5.64 → 5.58 | −0.05 | +0.21 |
| E (late) | light | 26.8 → 27.3 → 27.3 °C | 3.28 → 3.83 | +0.54 | +0.16 |
| I | heavy | 26.8 → 28.1 → 28.2 °C | 5.26 → 6.27 | +1.01 | +0.02 |
| F | heavy | 26.9 → 28.8 → 28.8 °C | 5.78 → 7.23 | +1.45 | +0.15 |
| G (late) | heavy | 25.3 → 26.8 → 26.8 °C | 7.01 → 7.70 | +0.69 | +0.11 |
| C (late; 27 hours only; the abnormal board) | heavy | 29.8 → 31.1 → 31.1 °C | 7.23 → 7.41 | +0.18 | +0.10 |

All numbers: [`warm.md`](warm.md).

- **Use is the cause.** The three heavily used boards drifted by +0.7 to +1.5 over 48 hours and were still rising;
  the lightly used boards stayed where they were (−0.3 to −0.1; board E rose by 0.5 in its first hours and then
  stayed). The late group repeats this from its own start, 12 hours later: it is the hours of use that count, not
  the time of day — the room is ruled out as the cause of the drift.
- **The boards do warm up with use** — the user's hypothesis is right about that: heavy use raises the quiet
  temperature by 1.3–1.9 °C within half an hour (light use: 0.3–0.7 °C, from the blocks themselves).
- **But the warming is not what moves the balance.** The temperature has reached its level after half an hour and
  then only follows the room; the balance keeps rising for two days. And the balance's true dependence on
  temperature can be read off the lightly used boards, whose score follows the room's ups and downs: about +0.2 per
  °C. A warming of 1.3–1.9 °C therefore explains 0.3–0.4 of the heavy boards' change — their first hours — and not
  the +0.7 to +1.5 that kept accumulating.
- **What fits is the plan's third explanation, ageing under use:** a change that accumulates with hours of heavy
  activity, does not level off within 48 hours, is not accompanied by a matching change of temperature, and starts
  when the use starts. (The speed of running pulses changed by at most 0.12 %.)
- This also explains Phase 1: there the ring was left oscillating between blocks on every board — a medium dose —
  and every board drifted.

**Conclusion.** The drift of the ring's balance is caused by use, and the boards do get 1–2 °C warmer with use, but
temperature accounts only for a small first part (+0.2 per °C); the rest accumulates with activity like wear or
trapped charge in the transistors. **Limits:** three heavy and four light boards, one bitstream, 48 hours; the
thermometer is the RP2350's, a few millimetres from the FPGA, valid in changes, not in absolute value; whether the
accumulated change recovers, and whether it needs the ring's own transistors to be active, is what the running
follow-up measures (WORKLOG item 25: recovery, parked at the other level, activity away from the ring). Journal
[43](../../docs/history/43_PULSE_RING_TEMPERATURE.md).

## Files
| File | What |
|---|---|
| `warm.png`, `warm.md` | the figure and the table (`pulse_decay/analyze_warm.py`) |
| `trials_warm_<board>.jsonl.gz`, `arm_<board>.txt` | every trial and quiet temperature read of stage 1; each board's mixes, dose and delay |
| `trials_stage0_<board>.jsonl.gz` | stage 0, the validation of the quiet read (boards I and A) |
