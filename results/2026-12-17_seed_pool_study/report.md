# Seed-pool study: every arm against pure random sampling

Nine boards per arm, 1 hour each (~2,950 circuits per board). Coverage = share of the 448 cells holding a circuit (objective > 0). Steady = window-to-window spread below 3 %. Every circuit measured once.

## Coverage

| Arm | Mean | Range | Boards above the baseline (same board) | After the pool | Boards reaching < 1 MHz / < 100 kHz | Rows reached (tangle bins) |
|---|---|---|---|---|---|---|
| random (baseline) | 7.6 % | 4.5–11.8 % | — | — | 6 / 3 | 1, 2, 3, 4 |
| loops | 14.1 % | 4.2–35.9 % | 6 of 9 | 4.3 % | 4 / 3 | 1, 2, 3, 4, 5, 6, 7 |
| loops_bg | 16.2 % | 5.1–34.8 % | 9 of 9 | 4.1 % | 5 / 3 | 1, 2, 3, 4, 5, 6, 7 |
| coupled | 17.0 % | 9.2–27.5 % | 9 of 9 | 6.1 % | 6 / 6 | 1, 2, 3, 4, 5, 6, 7 |
| biased | 14.4 % | 8.5–24.8 % | 9 of 9 | 3.5 % | 3 / 0 | 1, 2, 3, 4, 5, 6, 7 |
| elites | 20.6 % | 6.9–28.3 % | 9 of 9 | 7.4 % | 8 / 5 | 1, 2, 3, 4, 5 |
| rings | 10.4 % | 3.8–38.4 % | 2 of 9 | 2.6 % | 2 / 2 | 1, 2, 3, 4, 5, 6, 7 |
| slow | 13.2 % | 5.8–32.1 % | 8 of 9 | 4.2 % | 7 / 3 | 1, 2, 3, 4, 5 |

Rows: 0 = no loop, 1 = 1 node, 2 = 2, 3 = 3–4, 4 = 5–8, 5 = 9–16, 6 = 17–32, 7 = 33–64 nodes.

**Per board (% of the 448 cells):**

| Arm | A | B | C | D | E | F | G | H | I |
|---|---|---|---|---|---|---|---|---|---|
| random (baseline) | 7.6 | 9.6 | 11.8 | 10.7 | 5.4 | 6.9 | 6.7 | 4.5 | 5.4 |
| loops | 22.1 | 5.8 | 12.1 | 5.8 | 35.9 | 10.3 | 4.2 | 5.6 | 25.2 |
| loops_bg | 34.8 | 10.0 | 15.4 | 18.1 | 8.7 | 9.4 | 28.3 | 5.1 | 15.8 |
| coupled | 17.4 | 25.7 | 27.5 | 17.0 | 10.7 | 11.2 | 10.7 | 9.2 | 24.1 |
| biased | 14.7 | 17.2 | 24.8 | 16.3 | 8.9 | 11.6 | 13.6 | 8.5 | 13.8 |
| elites | 18.5 | 17.9 | 22.5 | 26.6 | 10.5 | 28.3 | 27.2 | 6.9 | 27.2 |
| rings | 6.7 | 6.0 | 11.2 | 8.9 | 4.5 | 3.8 | 38.4 | 10.0 | 4.5 |
| slow | 12.9 | 15.0 | 16.1 | 32.1 | 14.7 | 8.5 | 6.7 | 5.8 | 7.1 |

## Steady circuits

| Arm | Steady cells per board (mean) | Slowest steady circuit | Steady circuits below 100 kHz (all boards) |
|---|---|---|---|
| random (baseline) | 28.4 | 674.0 kHz (board C) | 0 |
| loops | 28.2 | 199.7 kHz (board C) | 0 |
| loops_bg | 43.1 | 110.3 kHz (board D) | 0 |
| coupled | 54.9 | 143.2 kHz (board C) | 0 |
| biased | 57.8 | 112.0 kHz (board C) | 0 |
| elites | 52.1 | 10.2 kHz (board I) | 10 |
| rings | 27.9 | 1,101.1 kHz (board C) | 0 |
| slow | 39.6 | 93.6 kHz (board C) | 1 |
