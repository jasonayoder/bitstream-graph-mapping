# Timing results

## PC stages (per genome, median of 50)

| Stage | Median (ms) |
|---|---|
| decode | 0.5 |
| compile | 20.1 |
| write_bin | 35.7 |
| verify | 2920.4 |
| template, first load | 5 |
| template, again (cached in memory) | 4.83 |

## On the board (board A; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 3 | 0.179 | 0.176 | 0.024 | 1.101 | 1.303 | 0.081 | 0.00 | 1.39 | 1.388 |
| analog 1.1 s | 8 | 8 | 0.178 | 0.176 | 0.024 | 1.101 | 1.303 | 4.637 | 0.00 | 10.52 | 1.315 |
| analog 2 ms | 1 | 5 | 0.179 | 0.178 | 0.024 | 0.003 | 0.206 | 0.076 | 0.00 | 0.29 | 0.287 |
| analog 2 ms | 32 | 32 | 0.179 | 0.177 | 0.024 | 0.003 | 0.205 | 0.924 | 0.00 | 7.01 | 0.219 |
| digital 16 cycles | 1 | 5 | 0.174 | 0.173 | 0.024 | 0.000 | 0.199 | 0.082 | 0.00 | 0.28 | 0.285 |
| digital 16 cycles | 32 | 32 | 0.175 | 0.173 | 0.024 | 0.000 | 0.199 | 0.886 | 0.00 | 6.71 | 0.210 |
| digital 4096 cycles | 1 | 5 | 0.180 | 0.174 | 0.024 | 0.006 | 0.210 | 0.073 | 0.00 | 0.29 | 0.287 |
| digital 4096 cycles | 32 | 32 | 0.180 | 0.173 | 0.024 | 0.006 | 0.209 | 0.938 | 0.00 | 7.11 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 8.2 s, timed-analog-measurement 18.4 s
