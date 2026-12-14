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

## On the board (board E; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 5 | 0.173 | 0.171 | 0.024 | 1.101 | 1.298 | 0.072 | 2.99 | 1.38 | 1.378 |
| analog 1.1 s | 8 | 16 | 0.176 | 0.175 | 0.024 | 1.101 | 1.301 | 3.336 | 9.47 | 10.51 | 1.314 |
| analog 1.1 s | 32 | 32 | 0.176 | 0.174 | 0.024 | 1.101 | 1.301 | 3.944 | 34.79 | 41.76 | 1.305 |
| analog 2 ms | 1 | 10 | 0.177 | 0.175 | 0.024 | 0.003 | 0.204 | 0.058 | 2.97 | 0.26 | 0.261 |
| analog 2 ms | 8 | 24 | 0.177 | 0.175 | 0.024 | 0.003 | 0.204 | 0.394 | 9.51 | 1.72 | 0.215 |
| analog 2 ms | 32 | 64 | 0.177 | 0.175 | 0.024 | 0.003 | 0.204 | 0.980 | 34.75 | 6.76 | 0.211 |
| digital 16 cycles | 1 | 10 | 0.176 | 0.175 | 0.024 | 0.000 | 0.200 | 0.090 | 2.98 | 0.29 | 0.294 |
| digital 16 cycles | 8 | 24 | 0.176 | 0.175 | 0.024 | 0.000 | 0.200 | 0.360 | 9.48 | 1.69 | 0.211 |
| digital 16 cycles | 32 | 64 | 0.176 | 0.175 | 0.024 | 0.000 | 0.200 | 0.958 | 34.65 | 6.66 | 0.208 |
| digital 4096 cycles | 1 | 10 | 0.183 | 0.176 | 0.024 | 0.006 | 0.212 | 0.085 | 2.99 | 0.30 | 0.302 |
| digital 4096 cycles | 8 | 24 | 0.182 | 0.175 | 0.024 | 0.006 | 0.211 | 0.412 | 9.52 | 1.81 | 0.226 |
| digital 4096 cycles | 32 | 64 | 0.183 | 0.176 | 0.024 | 0.006 | 0.212 | 1.032 | 34.77 | 7.09 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 8.1 s, timed-analog-measurement 18.0 s
