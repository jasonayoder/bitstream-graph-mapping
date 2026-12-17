# The seed-pool study's slow steady-looking circuits, re-measured: none is steady (2026-12-17)

**Question.** The user asked (WORKLOG item 19, verbatim): "Remeasure slow steady candidates". The overnight seed-pool
study ([results/2026-12-17_seed_pool_study](../2026-12-17_seed_pool_study/README.md)) measured every circuit once and
listed 93 circuits below 300 kHz that looked steady in that one measurement (spread between windows below 3 %),
the slowest at 10–18 kHz on board I. Are they really slow, steady oscillators?

**Setup.** Each of the 93 candidates measured again 10 times on the board that found it (A 1, B 13, C 64, D 7,
I 8), in random order, with the search's measurement: edge counts on pin 27, 5 windows of 200 ms after 100 ms
settling, every bitstream through the firmware interlock rules and the safety mask or full pin check. Control: the
8-node hand-built ring (~35 MHz, 0.02 %) 10 times on each of the five boards. Health check passed on every board
afterwards. A candidate counts as **confirmed** if at least 8 of its 10 repeats are steady (spread < 3 %) and its
median frequency is within 10 % of the original. Tool: `tools/studies/remeasure_candidates.py build|measure|report`.

## Result
![Spread against frequency, both on log scales. Grey dots, the original single measurements: 93 circuits between 10 and 300 kHz, all just below the 3 percent steadiness line. Thin lines connect each to an orange dot, its re-measured median: every one lies above the line, mostly between 4 and 20 percent spread and 100 to 400 kHz; the board-I circuits that were at 10 to 18 kHz move to 16 to 390 kHz with 24 to 60 percent spread. No green (confirmed) dots](remeasure.png)

| | |
|---|---|
| Confirmed | **0 of 93** |
| Steady repeats per candidate | 0 of 10 for 70 candidates; at most 4 of 10 |
| Median re-measured spread | 12.8 % (3.6–126 %), against 1–3 % in the original measurement |
| Frequency, re-measured / original | median 1.20 (0.47–22.8); 67 of 93 faster than first measured |
| Board I's 10–18 kHz circuits | now 16–390 kHz with 24–60 % spread; repeat-to-repeat range up to 40× |
| Control ring, every board | 10 of 10 steady, 34.3–37.2 MHz, 0.02–0.03 % |

Per-board and per-candidate tables: [`report.md`](report.md).

**Conclusion.** None of the slow steady-looking circuits is a steady oscillator: they are erratic circuits whose one
measurement happened to look steady. This is selection on luck (the "winner's curse"): with thousands of noisy
circuits per board, the map keeps exactly those whose single measurement looked slowest and steadiest, so lucky
readings collect in the slow, steady cells; most come back faster as well. The controls show the measurement itself
is sound. Consequences: the seed-pool study's coverage numbers stand (a cell counts any live circuit), but its
steady-cell counts and "slowest steady circuit" at the slow end are not real; claims of slow steady circuits need
re-measurement, and a search for them should re-measure elites while it runs (`reevaluate`, built for this and used
in the pilot, switched off in the baseline and the seed arms to compare plain sampling). Together with the rings and
dividers ([rings](../2026-12-16_ring_oscillators/README.md), [dividers](../2026-12-16_divider_chain/README.md)):
in the 8×8 clockless fabric, every steady circuit found so far is above ~1 MHz, and steady slow output has come
only from designed structure. Full story: [journal 34](../../docs/history/34_SEED_POOL_STUDY.md).

## Files
| File | What |
|---|---|
| `remeasure.png` | the figure: each candidate's original measurement and its re-measured median |
| `report.md` | per board (candidates, confirmed, control) and per candidate (original, re-measured, steady repeats, range) |
| `remeasure.csv` | the same per candidate, machine-readable |
| `candidates_<board>.json` | the candidates' genomes, original frequency and spread, and the control ring |
| `measurements_<board>.jsonl` | every re-measurement: circuit name and the 5 window frequencies |
