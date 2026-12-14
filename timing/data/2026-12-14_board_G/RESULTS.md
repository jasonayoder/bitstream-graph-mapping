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

## On the board (board G; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 3 | 0.181 | 0.179 | 0.024 | 1.101 | 1.305 | 0.079 | 0.00 | 1.39 | 1.388 |
| analog 1.1 s | 8 | 8 | 0.148 | 0.146 | 0.024 | 1.101 | 1.273 | 4.588 | 0.00 | 10.32 | 1.290 |
| analog 2 ms | 1 | 5 | 0.178 | 0.176 | 0.024 | 0.003 | 0.204 | 0.078 | 0.00 | 0.29 | 0.287 |
| analog 2 ms | 32 | 32 | 0.177 | 0.175 | 0.024 | 0.003 | 0.204 | 0.882 | 0.00 | 6.81 | 0.213 |
| digital 16 cycles | 1 | 5 | 0.178 | 0.176 | 0.024 | 0.000 | 0.202 | 0.083 | 0.00 | 0.29 | 0.287 |
| digital 16 cycles | 32 | 32 | 0.177 | 0.176 | 0.024 | 0.000 | 0.201 | 0.885 | 0.00 | 6.81 | 0.213 |
| digital 4096 cycles | 1 | 5 | 0.182 | 0.175 | 0.024 | 0.006 | 0.212 | 0.073 | 0.00 | 0.29 | 0.287 |
| digital 4096 cycles | 32 | 32 | 0.182 | 0.174 | 0.024 | 0.006 | 0.211 | 0.920 | 0.00 | 7.11 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 8.2 s, timed-analog-measurement 8.4 s
