# Chain calibration of the configurable reservoir bitstream: chain_v1_pairs

100 trials, variant v1, pattern `pairs`, board C.

| Node | Rise lag (samples) | Fall lag | Pulses come out | Overlap | Ones (input = 100 %) |
|---|---|---|---|---|---|
| 0 | 2 | 3 | 1 sample longer | 0.969 | 145% |
| 1 | 4 | 4 | unchanged | 0.664 | 86% |
| 2 | 2 | 2 | unchanged | 1.000 | 100% |
| 3 | 3 | 3 | unchanged | 0.788 | 79% |
| 4 | 2 | 2 | unchanged | 1.000 | 100% |
| 5 | 4 | 4 | unchanged | 1.000 | 100% |
| 6 | 2 | 3 | 1 sample longer | 0.995 | 149% |
| 7 | 3 | 3 | unchanged | 0.990 | 99% |
| 8 | 2 | 2 | unchanged | 1.000 | 100% |
| 9 | 3 | 3 | unchanged | 1.000 | 100% |
| 10 | 2 | 2 | unchanged | 1.000 | 100% |
| 11 | 4 | 4 | unchanged | 1.000 | 100% |
| 12 | 2 | 2 | unchanged | 1.000 | 100% |
| 13 | 3 | 3 | unchanged | 0.998 | 100% |
| 14 | 2 | 2 | unchanged | 1.000 | 100% |
| 15 | 3 | 3 | unchanged | 1.000 | 100% |
| 16 | 3 | 3 | unchanged | 0.999 | 100% |
| 17 | 4 | 4 | unchanged | 0.844 | 84% |
| 18 | 2 | 2 | unchanged | 1.000 | 100% |
| 19 | 3 | 3 | unchanged | 1.000 | 100% |
| 20 | 2 | 2 | unchanged | 1.000 | 100% |
| 21 | 3 | 3 | unchanged | 0.992 | 99% |
| 22 | 2 | 2 | unchanged | 0.997 | 100% |
| 23 | 4 | 4 | unchanged | 1.000 | 100% |

- Exact delayed copies of the input (equal lags, overlap of at least 0.99): 18 of 24 nodes (2, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23).
- Nodes that still have at least half of the input's ones: 24 of 24; the last of them is node 23.
