# 24-hour drift run on eight boards: summary

Start 2026-12-28 05:02; a block every 10 minutes. Balance score and index: see `pulse_decay/analyze_day.py`. Index columns: mean over the first 4 hours, hours 10–14, the last 4 hours (in standard deviations of each series over the run). Speed: change of the laps completed by running pulses, last 4 hours against the first 4. Reference: number of different (laps, fate) outcomes of mix 0 in the whole run.

| Board | Blocks | Sensitive series | Series that ended higher | Index, first 4 h | middle | last 4 h | Speed | Reference outcomes |
|---|---|---|---|---|---|---|---|---|
| A | 144 | 7 | 7 of 7 | -1.25 | +0.08 | +0.74 | +0.093 % | 4 |
| B | 144 | 6 | 6 of 6 | -1.13 | -0.28 | +0.93 | +0.067 % | 2 |
| C | 144 | 6 | 3 of 6 | +0.07 | -0.40 | +0.21 | -0.051 % | 4 |
| D | 144 | 9 | 9 of 9 | -1.04 | -0.36 | +1.03 | +0.057 % | 2 |
| E | 144 | 3 | 3 of 3 | -1.08 | -0.08 | +0.66 | — | 2 |
| F | 144 | 9 | 9 of 9 | -1.18 | -0.04 | +1.03 | +0.044 % | 2 |
| G | 144 | 5 | 5 of 5 | -1.30 | +0.05 | +0.66 | +0.041 % | 2 |
| I | 144 | 9 | 9 of 9 | -1.14 | +0.12 | +0.71 | +0.004 % | 2 |

## Do the boards move together beyond the common trend?

Correlation of the hourly means of the index after removing each board's straight-line trend:

| | A | B | C | D | E | F | G | I |
|---|---|---|---|---|---|---|---|---|
| A | — | +0.40 | -0.31 | +0.16 | +0.54 | +0.32 | +0.64 | +0.63 |
| B | +0.40 | — | +0.33 | +0.57 | +0.34 | +0.19 | +0.43 | +0.22 |
| C | -0.31 | +0.33 | — | +0.30 | -0.03 | +0.03 | -0.26 | -0.29 |
| D | +0.16 | +0.57 | +0.30 | — | +0.43 | +0.47 | +0.27 | +0.03 |
| E | +0.54 | +0.34 | -0.03 | +0.43 | — | +0.54 | +0.69 | +0.36 |
| F | +0.32 | +0.19 | +0.03 | +0.47 | +0.54 | — | +0.26 | +0.09 |
| G | +0.64 | +0.43 | -0.26 | +0.27 | +0.69 | +0.26 | — | +0.50 |
| I | +0.63 | +0.22 | -0.29 | +0.03 | +0.36 | +0.09 | +0.50 | — |
