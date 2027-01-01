# Chain calibration of the configurable reservoir bitstream: chain_v1_inputs

100 trials, variant v1, pattern `inputs`, board C.

| Node | Rise lag (samples) | Fall lag | Pulses come out | Overlap | Ones (input = 100 %) |
|---|---|---|---|---|---|
| 0 | 2 | 3 | 1 sample longer | 0.940 | 141% |
| 1 | 2 | 2 | unchanged | 1.000 | 100% |
| 2 | 2 | 2 | unchanged | 1.000 | 100% |
| 3 | 2 | 2 | unchanged | 1.000 | 100% |
| 4 | 2 | 2 | unchanged | 1.000 | 100% |
| 5 | 2 | 2 | unchanged | 1.000 | 100% |
| 6 | 2 | 3 | 1 sample longer | 0.941 | 141% |
| 7 | 2 | 3 | 1 sample longer | 0.986 | 148% |
| 8 | 2 | 2 | unchanged | 1.000 | 100% |
| 9 | 2 | 2 | unchanged | 1.000 | 100% |
| 10 | 2 | 2 | unchanged | 1.000 | 100% |
| 11 | 2 | 3 | 1 sample longer | 0.958 | 144% |
| 12 | 2 | 2 | unchanged | 1.000 | 100% |
| 13 | 2 | 2 | unchanged | 1.000 | 100% |
| 14 | 2 | 2 | unchanged | 1.000 | 100% |
| 15 | 2 | 2 | unchanged | 1.000 | 100% |
| 16 | 3 | 3 | unchanged | 0.977 | 102% |
| 17 | 2 | 2 | unchanged | 1.000 | 100% |
| 18 | 2 | 2 | unchanged | 1.000 | 100% |
| 19 | 2 | 2 | unchanged | 1.000 | 100% |
| 20 | 2 | 2 | unchanged | 1.000 | 100% |
| 21 | 2 | 2 | unchanged | 1.000 | 100% |
| 22 | 2 | 2 | unchanged | 0.980 | 102% |
| 23 | 2 | 2 | unchanged | 1.000 | 100% |

- Exact delayed copies of the input (equal lags, overlap of at least 0.99): 18 of 24 nodes (1, 2, 3, 4, 5, 8, 9, 10, 12, 13, 14, 15, 17, 18, 19, 20, 21, 23).
- Nodes that still have at least half of the input's ones: 24 of 24; the last of them is node 23.
