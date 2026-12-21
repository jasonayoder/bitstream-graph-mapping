# 4-day QD study, days 1–2: which start makes MAP-Elites fill the slow-oscillator map best? (2026-12-21, interim)

**Question.** The user asked (WORKLOG item 19, verbatim): "Id like to try running more qd variance maximization runs
over this weekend and next week. Help.me.sketch a plan to use them for the next 4 days that will help capture
useful.data on what is most effective" — on the slow-oscillator map with the current objective (user: "Slow osc map,
not var max", "keep current"). Days 1–2 ask: does the best way of generating starting circuits
([results/2026-12-18_seed_generators](../2026-12-18_seed_generators/README.md)) still win once the search runs, and is
that robust (new seeds, twice as long)? Days 3 (search settings) and 4 (re-measurement of the elites, cross-board check,
reference run) follow; this is an interim report.

**Setup.** Boards A–F and I (board G kept free for GLaDOS tests; board H has left the lab), one archive per board.
Mode `twoin` 8×8, input-free, clockless; oscillation task (edge counts on pin 27, 5 × 200 ms windows); objective
steadiness × slowness; map 56 frequency bins × 8 loop-size rows = 448 cells (as in the random baseline). MAP-Elites
with batches of 32 new circuits plus **20 % re-measured elites** (the worse score counts; an elite whose re-measured
frequency falls in another cell moves there). Each arm starts from 1,000 circuits, then mutates the map's entries.
Day 1 (2026-12-19, 5 h per arm): starts `random`, `gate_loops`, `loop_readout`, `mixed` (500 gate_loops + 500
coupled), pools generated with seed 3. Day 2 (12-19/20, 10 h per arm, new run seed and pools with seed 4, order
reversed): `mixed`, `gate_loops`. Each day ends with a 1-hour pure-random control (no search). Configs
`configs/qd4/day1/`, `configs/qd4/day2/`; all 56 board runs ended normally, every health check passed
(`day*_progress.log`). Analysis: `tools/analysis/qd4_study.py`.

## Result
![Left: share of the 448 map cells held by the archive against measurements per board, mean of seven boards. Day 1 (dashed, 5 hours): gate_loops and mixed climb fastest to about 60 and 58 percent, loop_readout 51, random start 31; the 1-hour controls stay near 8 to 9 percent. Day 2 (solid, 10 hours, new seeds): gate_loops reaches 56 percent at the day-1 budget and 64 percent at the end, still rising slowly; mixed lags at 42 percent mid-way and ends at 54. Shaded: the range over boards of day-2 gate_loops. Right: every board's final share per arm: gate_loops 57 to 72 percent on day 2; mixed 33 to 67](coverage.png)

| Day | Start | At 3,000 measurements | At 14,800 (day 1's budget) | At 29,700 | At the end | Range over boards |
|---|---|---|---|---|---|---|
| 1 | random | 10.7 % | 30.6 % | — | 30.7 % | 18–46 % |
| 1 | **gate_loops** | 31.5 % | **60.4 %** | — | 60.4 % | 32–70 % |
| 1 | loop_readout | 21.2 % | 51.2 % | — | 50.8 % | 38–59 % |
| 1 | mixed | 29.9 % | 58.1 % | — | 58.3 % | 51–67 % |
| 2 | **gate_loops** (new seeds) | 26.3 % | **56.0 %** | **64.2 %** | 64.2 % | 57–72 % |
| 2 | mixed (new seeds) | 24.3 % | 42.2 % | 54.2 % | 54.0 % | 33–67 % |
| 1 / 2 | control (1 h, no search) | 8.1 % / 9.0 % | — | — | — | 5–14 % |

Measurements = new circuits + re-measured elites (the boards' time budget; about 15 % are re-measurements). Full
table with the re-measurement counts and every board: [`report.md`](report.md).

- **A good start doubles the outcome.** With the same search and budget, a `gate_loops` start fills about twice as
  much of the map as a random start (60 % against 31 % after 5 hours), and it is ahead from the first 1,000
  measurements. The search goes beyond what random circuits can reach at all (half the map).
- **`gate_loops` is robust; `mixed` is not.** With new seeds `gate_loops` reached nearly the same coverage at the same
  budget (56 % against 60 %) and was the most even across boards after 10 hours (57–72 %); `mixed` dropped from 58 %
  to 42 % at the same budget, mostly through one weak board.
- **Slowing, not stopped.** Between 5 and 10 hours `gate_loops` gained about 8 points, against 56 in the first 5; at
  the end it still added about 9 cells per 2,000 measurements.
- **Many elites are not stable.** About half of all re-measured elites moved to another cell (gate_loops, day 1: 1,109
  of 2,264 re-measurements per board), i.e. their frequency changed by more than a bin (about ±12 %) between
  measurements. Re-measurement keeps the map honest, but which cells hold *steady* circuits is still open — day 4.
- **No drift between days:** the 1-hour controls (8.1 %, 9.0 %) are close to the earlier random baselines (7.6 % and
  8.2 % on nine boards, which included G and H).

**Conclusion (interim).** Start MAP-Elites on this map from a `gate_loops` pool: it is the best and the most reliable
of the starts tried, and longer runs keep paying slowly. What this does not show yet: whether the held cells are
steady (day 4 re-measures the elites 10×), whether the elites transfer between boards, and which search settings work
best (day 3, running). One run per arm and day; board H took no part. Full story: journal 36.

## Files
| File | What |
|---|---|
| `coverage.png` | the figure: coverage against measurements per arm, and every board's final coverage |
| `report.md` | coverage at 1,000 / 3,000 / 7,500 / 14,800 / 29,700 measurements and at the end, range, recent gain, re-measured / moved / dropped elites, per board |
| `day1_progress.log`, `day2_progress.log` | the launcher's logs: start and end of every arm, exit codes, health checks |
