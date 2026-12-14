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

## On the board (board B; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 3 | 0.177 | 0.175 | 0.024 | 1.101 | 1.302 | 0.083 | 0.00 | 1.39 | 1.389 |
| analog 1.1 s | 8 | 8 | 0.177 | 0.175 | 0.024 | 1.101 | 1.302 | 4.643 | 0.00 | 10.52 | 1.315 |
| analog 2 ms | 1 | 5 | 0.179 | 0.177 | 0.024 | 0.003 | 0.205 | 0.077 | 0.00 | 0.29 | 0.287 |
| analog 2 ms | 32 | 32 | 0.179 | 0.177 | 0.024 | 0.003 | 0.205 | 0.868 | 0.00 | 6.81 | 0.213 |
| digital 16 cycles | 1 | 5 | 0.177 | 0.175 | 0.024 | 0.000 | 0.201 | 0.084 | 0.00 | 0.29 | 0.288 |
| digital 16 cycles | 32 | 32 | 0.177 | 0.176 | 0.024 | 0.000 | 0.201 | 0.884 | 0.00 | 6.81 | 0.213 |
| digital 4096 cycles | 1 | 5 | 0.183 | 0.177 | 0.024 | 0.006 | 0.213 | 0.071 | 0.00 | 0.29 | 0.287 |
| digital 4096 cycles | 32 | 32 | 0.183 | 0.176 | 0.024 | 0.006 | 0.213 | 0.906 | 0.00 | 7.11 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 8.1 s, timed-analog-measurement 8.5 s
