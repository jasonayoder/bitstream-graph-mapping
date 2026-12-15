# Timing results

## PC stages (per genome, median of 50)

| Stage | Median (ms) |
|---|---|
| decode | 0.53 |
| compile | 20.03 |
| write_bin | 35.75 |
| S3 firmware interlock | 0.65 |
| fast check (safety mask) | 0.18 |
| S4 full decode (samples only) | 2924.65 |
| full check S3 + S4 (before the fast check) | 2925.17 |
| template, first load | 5 |
| template, again (cached in memory) | 5.02 |

## On the board (board E; medians per evaluation, seconds)

| Case | Batch | n | USB write (host) | USB receive (RP) | FPGA programming (RP) | programmed → result | board total | result → PC | build per batch | send → last result | per evaluation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| analog 1.1 s | 1 | 5 | 0.177 | 0.175 | 0.024 | 1.101 | 1.302 | 0.032 | 0.06 | 1.33 | 1.332 |
| analog 1.1 s | 8 | 16 | 0.177 | 0.175 | 0.024 | 1.101 | 1.302 | 4.621 | 0.37 | 10.49 | 1.312 |
| analog 1.1 s | 32 | 32 | 0.177 | 0.175 | 0.024 | 1.101 | 1.302 | 4.022 | 1.36 | 41.82 | 1.307 |
| analog 2 ms | 1 | 10 | 0.177 | 0.176 | 0.024 | 0.003 | 0.204 | 0.019 | 0.06 | 0.22 | 0.225 |
| analog 2 ms | 8 | 24 | 0.176 | 0.174 | 0.024 | 0.003 | 0.203 | 0.790 | 0.37 | 1.72 | 0.215 |
| analog 2 ms | 32 | 64 | 0.177 | 0.175 | 0.024 | 0.003 | 0.204 | 0.864 | 1.34 | 6.80 | 0.212 |
| digital 16 cycles | 1 | 10 | 0.176 | 0.174 | 0.024 | 0.000 | 0.199 | 0.036 | 0.05 | 0.24 | 0.239 |
| digital 16 cycles | 8 | 24 | 0.175 | 0.173 | 0.024 | 0.000 | 0.199 | 0.718 | 0.35 | 1.62 | 0.203 |
| digital 16 cycles | 32 | 64 | 0.176 | 0.175 | 0.024 | 0.000 | 0.200 | 0.899 | 1.32 | 6.81 | 0.213 |
| digital 4096 cycles | 1 | 10 | 0.182 | 0.176 | 0.024 | 0.006 | 0.212 | 0.023 | 0.06 | 0.23 | 0.234 |
| digital 4096 cycles | 8 | 24 | 0.183 | 0.176 | 0.024 | 0.006 | 0.212 | 0.838 | 0.37 | 1.81 | 0.227 |
| digital 4096 cycles | 32 | 64 | 0.181 | 0.175 | 0.024 | 0.006 | 0.211 | 0.934 | 1.37 | 7.12 | 0.222 |

Reservation (incl. firmware flash if the board changed state): clocked-digital-stream 8.1 s, timed-analog-measurement 18.0 s
