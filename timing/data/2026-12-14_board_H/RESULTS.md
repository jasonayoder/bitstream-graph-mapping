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

## On the board (board H; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 3 | 0.177 | 0.174 | 0.024 | 1.101 | 1.301 | 0.085 | 0.00 | 1.39 | 1.389 |
| analog 1.1 s | 8 | 8 | 0.174 | 0.172 | 0.024 | 1.101 | 1.299 | 4.667 | 0.00 | 10.52 | 1.315 |
| analog 2 ms | 1 | 5 | 0.178 | 0.176 | 0.024 | 0.003 | 0.204 | 0.074 | 0.00 | 0.29 | 0.287 |
| analog 2 ms | 32 | 32 | 0.162 | 0.161 | 0.024 | 0.003 | 0.189 | 0.858 | 0.00 | 6.40 | 0.200 |
| digital 16 cycles | 1 | 5 | 0.178 | 0.176 | 0.024 | 0.000 | 0.202 | 0.087 | 0.00 | 0.29 | 0.287 |
| digital 16 cycles | 32 | 32 | 0.177 | 0.176 | 0.024 | 0.000 | 0.201 | 0.877 | 0.00 | 6.80 | 0.213 |
| digital 4096 cycles | 1 | 5 | 0.183 | 0.177 | 0.024 | 0.006 | 0.213 | 0.071 | 0.00 | 0.29 | 0.286 |
| digital 4096 cycles | 32 | 32 | 0.182 | 0.175 | 0.024 | 0.006 | 0.212 | 0.924 | 0.00 | 7.11 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 7.9 s, timed-analog-measurement 8.3 s
