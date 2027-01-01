# Chain calibration of the configurable reservoir bitstream: chain_v2_chain

200 trials, variant v2, pattern `chain`, board C.

| Node | Rise lag (samples) | Fall lag | Pulses come out | Overlap | Ones (input = 100 %) |
|---|---|---|---|---|---|
| 0 | 2 | 2 | unchanged | 1.000 | 100% |
| 1 | 3 | 3 | unchanged | 1.000 | 100% |
| 2 | 4 | 4 | unchanged | 1.000 | 100% |
| 3 | 5 | 5 | unchanged | 0.975 | 103% |
| 4 | 6 | 7 | 1 sample longer | 0.987 | 149% |
| 5 | 8 | 8 | unchanged | 1.000 | 100% |
| 6 | 9 | 9 | unchanged | 1.000 | 100% |
| 7 | 10 | 10 | unchanged | 1.000 | 100% |
| 8 | 11 | 11 | unchanged | 1.000 | 100% |
| 9 | 12 | 12 | unchanged | 1.000 | 100% |
| 10 | 14 | 14 | unchanged | 0.920 | 109% |
| 11 | 14 | 15 | 1 sample longer | 0.838 | 126% |
| 12 | 16 | 16 | unchanged | 0.870 | 115% |
| 13 | 16 | 17 | 1 sample longer | 0.960 | 143% |
| 14 | 18 | 18 | unchanged | 0.894 | 112% |
| 15 | 19 | 19 | unchanged | 0.935 | 107% |
| 16 | 20 | 21 | 1 sample longer | 1.000 | 149% |
| 17 | 21 | 22 | 1 sample longer | 1.000 | 149% |
| 18 | 22 | 23 | 1 sample longer | 1.000 | 149% |
| 19 | 23 | 24 | 1 sample longer | 1.000 | 149% |
| 20 | 24 | 25 | 1 sample longer | 1.000 | 149% |
| 21 | 26 | 27 | 1 sample longer | 0.914 | 137% |
| 22 | 27 | 28 | 1 sample longer | 0.996 | 149% |
| 23 | 28 | 29 | 1 sample longer | 0.990 | 148% |

- Exact delayed copies of the input (equal lags, overlap of at least 0.99): 8 of 24 nodes (0, 1, 2, 5, 6, 7, 8, 9).
- Nodes that still have at least half of the input's ones: 24 of 24; the last of them is node 23.
- One hop takes 1.13 samples (23.5 ns): the slope of the rise lags over the 24 nodes that follow the input (overlap of at least 0.8).
