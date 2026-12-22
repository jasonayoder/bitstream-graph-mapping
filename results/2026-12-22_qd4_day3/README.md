# 4-day QD study, day 3: which search settings help MAP-Elites on the slow-oscillator map? (2026-12-22, interim)

**Question.** Day 3 of the user's 4-day study of "what is most effective" for MAP-Elites on the slow-oscillator map
(WORKLOG item 19; days 1–2: [results/2026-12-21_qd4_days1-2](../2026-12-21_qd4_days1-2/README.md)). With the start
fixed to the winner of days 1–2 (a `gate_loops` pool), do the search's own settings matter: how many bits a mutation
flips, and whether crossover is used?

**Setup.** Boards A–F and I (G kept free), one archive per board, 2026-12-21, 5 hours per arm, one after another:
8 expected bit-flips per mutant (`flips8`), 3 flips without crossover (`nocx`), 1 flip (`flips1`), and 3 flips with
crossover 0.3 — the setting of days 1–2 (`flips3`, the reference); then a 1-hour random-sampling control. Every arm
starts from the same pool (1,000 `gate_loops` circuits, pool seed 5) with the same run seed, so only the setting
differs. Otherwise as on days 1–2: 20 % of each batch re-measures elites; map 56 × 8 = 448 cells. Configs
`configs/qd4/day3/`; all 35 board runs ended normally, every health check passed (`day3_progress.log`).

## Result
![Left: share of the 448 map cells held against measurements per board, mean of seven boards, for the four settings: all start alike; 3 flips with crossover ends highest at 57.7 percent, 8 flips 54.2, 1 flip 50.1, no crossover 48.3; the one-hour control stays below 10 percent. Right: every board's final share per arm: 3 flips with crossover is the tightest, 54 to 60 percent; 1 flip and no crossover spread from 30 to 60 percent](coverage.png)

| Setting | At 3,000 measurements | At 7,500 | At the end (~14,850) | Range over boards |
|---|---|---|---|---|
| **3 flips, crossover 0.3** (reference) | 29.3 % | 46.1 % | **57.7 %** | 54–60 % |
| 8 flips, crossover 0.3 | 31.3 % | 45.3 % | 54.2 % | 50–61 % |
| 1 flip, crossover 0.3 | 24.4 % | 40.1 % | 50.1 % | 30–60 % |
| 3 flips, no crossover | 28.7 % | 41.6 % | 48.3 % | 36–57 % |
| control (1 h, no search) | 9.5 % | — | — | 6–15 % |

Full table and every board: [`report.md`](report.md).

- **The setting already in use is the best of the four**, and the most even across boards (54–60 %).
- **Crossover helps:** without it the map ends 9 points lower (48 % against 58 %) and one board falls to 36 %.
- **Small mutations are slower:** 1 flip ends 8 points lower, with one board stuck at 30 %. 8 flips is about as good
  as 3 early on and ends 3 points lower.
- **How sure:** the same recipe (`gate_loops`, 3 flips, crossover) gave 60.4 %, 56.0 % and 57.7 % at this budget on
  three days with different seeds, a spread of about 4 points. So "8 flips is slightly worse" is within that spread;
  "no crossover" and "1 flip" are outside it, but each ran once, and the arms ran at different times of day.

**Conclusion (interim).** Keep 3 flips with crossover. Mutation strength matters little between 3 and 8 flips;
dropping crossover or mutating one bit at a time costs coverage and makes some boards stall. Day 4 follows: the
elites re-measured (on their own and on another board) and a 12-hour reference run of this recipe. Full story:
[journal 36](../../docs/history/36_QD4_STUDY.md).

## Files
| File | What |
|---|---|
| `coverage.png` | the figure: coverage against measurements per setting, and every board's final coverage |
| `report.md` | coverage at fixed budgets and at the end, range, recent gain, re-measured / moved / dropped elites, per board |
| `day3_progress.log` | the launcher's log: start and end of every arm, exit codes, health checks |
