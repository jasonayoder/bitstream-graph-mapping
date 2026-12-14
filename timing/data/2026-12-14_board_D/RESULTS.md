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

## On the board (board D; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 3 | 0.181 | 0.180 | 0.024 | 1.101 | 1.306 | 0.078 | 0.00 | 1.39 | 1.388 |
| analog 1.1 s | 8 | 8 | 0.178 | 0.176 | 0.024 | 1.101 | 1.303 | 4.646 | 0.00 | 10.52 | 1.315 |
| analog 2 ms | 1 | 5 | 0.178 | 0.176 | 0.024 | 0.003 | 0.204 | 0.074 | 0.00 | 0.29 | 0.287 |
| analog 2 ms | 32 | 32 | 0.179 | 0.177 | 0.024 | 0.003 | 0.205 | 0.897 | 0.00 | 6.90 | 0.216 |
| digital 16 cycles | 1 | 5 | 0.178 | 0.177 | 0.024 | 0.000 | 0.202 | 0.078 | 0.00 | 0.29 | 0.287 |
| digital 16 cycles | 32 | 32 | 0.178 | 0.176 | 0.024 | 0.000 | 0.201 | 0.890 | 0.00 | 6.81 | 0.213 |
| digital 4096 cycles | 1 | 5 | 0.182 | 0.175 | 0.024 | 0.006 | 0.212 | 0.070 | 0.00 | 0.29 | 0.288 |
| digital 4096 cycles | 32 | 32 | 0.184 | 0.177 | 0.024 | 0.006 | 0.213 | 0.915 | 0.00 | 7.11 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 8.6 s, timed-analog-measurement 8.4 s
