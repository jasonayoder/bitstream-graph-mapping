# The 4-day QD study of the slow-oscillator map: what is most effective, and how much of a map is real (2026-12-23)

**Question.** The user asked (WORKLOG item 19, verbatim): "Id like to try running more qd variance maximization runs
over this weekend and next week. Help.me.sketch a plan to use them for the next 4 days that will help capture
useful.data on what is most effective" — on the slow-oscillator map with the current objective (steadiness ×
slowness). This is the final report: the recipe (days 1–3), and day 4's check of what a finished map is worth —
its elites re-measured on their own board and on another board — plus a 12-hour reference run.

**Setup.** Boards A–F and I (G kept free for other work; H has left the lab), one archive per board, 2026-12-19 to
12-22. Mode `twoin` 8×8, input-free, clockless; edge counts on pin 27, 5 × 200 ms windows; map 56 frequency bins × 8
loop-size rows = 448 cells; MAP-Elites with 20 % of each batch re-measuring elites; every day ends with a 1-hour
random-sampling control. Day 1: four starts, 5 h each. Day 2: the best two, 10 h, new seeds. Day 3: four search
settings, 5 h each. Day 4: the 2,013 final elites of day 2's `gate_loops` maps measured 10× on their own board and 3×
on a neighbouring board (A → B → C → D → E → F → I → A; `tools/studies/qd4_elites.py`), then the winning recipe for
12 h with new seeds. 119 board runs and 14 elite measurements, all ended normally; every health check passed.
Earlier reports: [days 1–2](../2026-12-21_qd4_days1-2/README.md), [day 3](../2026-12-22_qd4_day3/README.md).

## Result 1: the recipe
![Left: map cells held against measurements per board for day 2's 10-hour runs (dashed) and day 4's 12-hour reference run (solid): the gate_loops recipe reaches 56 to 58 percent at 14,800 measurements, 64 to 66 percent at 29,700, and 67.8 percent after 12 hours, still rising slowly; the mixed start lags; controls stay near 10 percent. Right: every board's final share per arm; the reference run ends between 62 and 72 percent on all seven boards](coverage.png)

| What was compared | Result (share of the 448 cells held, mean of 7 boards) |
|---|---|
| Start (day 1, 5 h) | `gate_loops` 60.4 %, mixed 58.3 %, `loop_readout` 50.8 %, random 30.7 % |
| Robustness (day 2, new seeds) | `gate_loops` 56.0 % at 5 h, 64.2 % at 10 h; mixed 42.2 % / 54.0 % |
| Search settings (day 3, 5 h) | 3 flips + crossover 57.7 %, 8 flips 54.2 %, 1 flip 50.1 %, no crossover 48.3 % |
| Reference run (day 4) | 57.5 % at 5 h, 65.5 % at 10 h, **67.8 % at 12 h** (62–72 % over boards), +5 cells per 2,000 measurements at the end |
| Random sampling, 1 h (every day) | 8.1 %, 9.0 %, 9.5 %, 10.0 % |

**The recipe:** start MAP-Elites from 1,000 `gate_loops` circuits (a random loop whose nodes do random logic), 3
expected bit-flips per mutant, crossover 0.3, 20 % re-measurement. It gave 60.4 / 56.0 / 57.7 / 57.5 % after 5 hours
on four days with four different seeds — reproducible within about 4 points — and twice a random start's coverage.
Longer runs keep paying, slowly: +8 points from hour 5 to 10, +2 from 10 to 12.

## Result 2: how much of a finished map is real
![Two scatter plots of median re-measured frequency against the frequency of the elite's map cell, log scales. Left, on the board that found them: above about 4 MHz the points lie on the diagonal and are confirmed; below 1 MHz they scatter over one to two decades around the diagonal and almost none are confirmed. Right, on another board: only elites above 4 MHz stay near the diagonal; nearly all slower ones jump up to bands near 10 and 30 MHz](elites.png)

| Frequency of the elite's cell | Elites | Confirmed on their own board | Confirmed on another board |
|---|---|---|---|
| > 4 MHz | 474 | **96 %** | 50 % |
| 1 – 4 MHz | 262 | 48 % | 3 % |
| 100 kHz – 1 MHz | 394 | 7 % | 0 % |
| < 100 kHz | 883 | **0 %** | 0 % |
| all | 2,013 | 30 % (607) | 12 % (243) |

Confirmed = oscillating and steady (spread between windows below 3 %) in at least 8 of 10 repeats (3 of 3 on the
other board), with the median frequency within one bin of the elite's cell. Per board and all columns:
[`elites_report.md`](elites_report.md).

- **Fast cells are real, slow cells are not.** Above 4 MHz almost every elite is a steady oscillator at its cell's
  frequency. Below 100 kHz not one of 883 is: they still oscillate (95 % alive), but their frequency wanders over one
  to two decades from measurement to measurement. In between it falls off steadily.
- **A map's real size is about a third of its nominal size:** 607 confirmed elites on 7 boards = 87 cells per board,
  19 % of the map, against the 64 % the archives held. The confirmed cells are the fast ones.
- **Slow circuits do not carry over to another board at all.** On a neighbouring board nearly all elites from below
  4 MHz run at about 10 or 30 MHz — steadily: 57 % of all elites are steady on the other board, at the wrong
  frequency. So the slow behaviour is not a property of the circuit as wired, but of that board's particular
  physics acting on it. Even of the fast elites only half keep their frequency within a bin.
- **Re-measuring during the run is not enough** to keep unstable elites out: with 20 % re-measurement the slow cells
  stay full of circuits that happened to measure in their cell once more.

**Conclusion.** For filling the map, the recipe above is the most effective found and is reproducible. But what the
map then holds splits in two: about 87 steady oscillators per board between roughly 1 and 40 MHz, and several hundred
slow, erratic, board-specific circuits that fill the cells below 1 MHz without being steady oscillators — the
objective's steadiness term does not prevent this, because a cell only needs one occupant and an erratic circuit's
lucky measurement is enough. This agrees with every earlier check (0 of 93 slow candidates confirmed; hand-built rings
no slower than 4.3 MHz on this fabric): steady slow oscillation is not available in the 8×8 clockless fabric, and the
search fills the slow cells with something else. What would change that (the user decides): requiring several
measurements before a circuit may enter a slow cell (so only steady circuits can hold one); a larger fabric with
room for dividers (about 20 nodes per halving, shown to work by hand); or treating the erratic slow circuits as the
object of study instead. Limits: one elite set (day 2's `gate_loops` maps); the other-board check used one
neighbour per board and 3 repeats; each recipe comparison ran once per day. Full story:
[journal 36](../../docs/history/36_QD4_STUDY.md).

## Files
| File | What |
|---|---|
| `coverage.png`, `report.md` | days 2 and 4: coverage against measurements, at fixed budgets and at the end, per board |
| `elites.png` | day 4: re-measured frequency against the cell's frequency, own board and other board |
| `elites_report.md` | day 4: alive / steady / in-bin / confirmed shares per board and per frequency band |
| `elites.csv` | day 4: one row per elite and set (own, cross) with its repeats' summary |
| `day4_progress.log` | the launcher's log of day 4 |
