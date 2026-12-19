# Seed-generation study: ten generators against pure random genomes

Nine boards per arm, 1.2 hours each (~3,550 circuits per board), every circuit taken from the arm's generator (no mutation, no earlier circuits). Coverage = share of the 448 cells holding a live circuit, mean of nine boards. Slope = new cells per 1,000 circuits over the last 500 circuits.

| Arm | At 1,000 | At 2,900 | At the end | Range at the end | Boards above the random control (same board, at the end) | End slope | Live circuits | Rows reached | Boards reaching < 1 MHz / < 100 kHz |
|---|---|---|---|---|---|---|---|---|---|
| random (control) | 5.2 % | 7.3 % | 8.2 % | 4.9–13.2 % | — | 0.89 % | 11 % | 1, 2, 3, 4 | 5 / 3 |
| gate_loops | 13.1 % | 16.8 % | 17.8 % | 11.6–31.0 % | 9 of 9 | 1.39 % | 19 % | 2, 3, 4, 5, 6, 7 | 9 / 9 |
| biased | 9.5 % | 12.4 % | 12.8 % | 8.3–22.3 % | 9 of 9 | 0.99 % | 17 % | 1, 2, 3, 4, 5, 6 | 7 / 4 |
| coupled | 8.7 % | 10.6 % | 11.1 % | 9.6–17.0 % | 9 of 9 | 0.79 % | 56 % | 4, 5, 6, 7 | 9 / 9 |
| copy_heavy | 6.8 % | 9.5 % | 9.9 % | 6.2–16.3 % | 9 of 9 | 0.35 % | 14 % | 1, 2, 3, 4 | 7 / 4 |
| self_loops | 6.5 % | 8.6 % | 9.1 % | 5.1–15.6 % | 8 of 9 | 0.94 % | 33 % | 1, 2, 3, 4 | 8 / 5 |
| loop_readout | 12.5 % | 15.8 % | 16.7 % | 12.9–28.3 % | 9 of 9 | 1.64 % | 28 % | 2, 3, 4, 5, 6, 7 | 7 / 7 |
| stratified | 6.8 % | 7.4 % | 7.5 % | 4.5–11.4 % | 1 of 9 | 0.10 % | 99 % | 1, 2, 3, 4, 5, 6, 7 | 4 / 1 |
| sparse | 4.9 % | 6.8 % | 7.3 % | 4.0–12.9 % | 1 of 9 | 0.40 % | 9 % | 1, 2, 3 | 5 / 3 |
| loops | 4.6 % | 4.9 % | 5.0 % | 3.8–7.6 % | 0 of 9 | 0.15 % | 100 % | 2, 3, 4, 5, 6, 7 | 2 / 1 |
| loops_bg | 4.7 % | 5.0 % | 5.0 % | 3.8–8.0 % | 0 of 9 | 0.00 % | 100 % | 2, 3, 4, 5, 6, 7 | 2 / 1 |

Reference: the random baseline of 2026-12-16 (1 hour, ~2,950 circuits): 5.1 % at 1,000, 7.3 % at 2,900 circuits.

Rows: 0 = no loop, 1 = 1 node, 2 = 2, 3 = 3–4, 4 = 5–8, 5 = 9–16, 6 = 17–32, 7 = 33–64 nodes.

**At the end, per board (% of the 448 cells):**

| Arm | A | B | C | D | E | F | G | H | I |
|---|---|---|---|---|---|---|---|---|---|
| random (control) | 8.5 | 9.6 | 13.2 | 11.2 | 6.2 | 7.1 | 6.9 | 4.9 | 6.2 |
| gate_loops | 17.0 | 19.4 | 31.0 | 21.4 | 12.7 | 14.5 | 16.7 | 11.6 | 15.4 |
| biased | 12.7 | 13.6 | 22.3 | 16.3 | 9.2 | 11.6 | 11.8 | 8.3 | 9.8 |
| coupled | 10.7 | 10.9 | 17.0 | 12.3 | 9.6 | 9.6 | 9.6 | 9.6 | 10.5 |
| copy_heavy | 10.3 | 12.3 | 16.3 | 12.1 | 6.5 | 8.9 | 8.9 | 6.2 | 7.6 |
| self_loops | 8.7 | 11.2 | 15.6 | 10.7 | 7.1 | 8.9 | 8.3 | 5.1 | 6.5 |
| loop_readout | 16.1 | 16.7 | 28.3 | 20.1 | 13.4 | 14.3 | 13.8 | 12.9 | 14.7 |
| stratified | 7.6 | 8.7 | 11.4 | 10.3 | 6.5 | 6.2 | 6.2 | 4.5 | 5.8 |
| sparse | 6.7 | 8.5 | 12.9 | 8.9 | 5.4 | 7.1 | 7.1 | 4.0 | 4.9 |
| loops | 5.4 | 5.1 | 7.6 | 6.2 | 3.8 | 4.7 | 4.5 | 3.8 | 4.0 |
| loops_bg | 5.4 | 4.7 | 8.0 | 6.5 | 3.8 | 4.5 | 4.5 | 3.8 | 4.0 |
