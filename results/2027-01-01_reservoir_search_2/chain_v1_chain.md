# Chain calibration of the configurable reservoir bitstream: chain_v1_chain

200 trials, variant v1, pattern `chain`, board C.

| Node | Rise lag (samples) | Fall lag | Pulses come out | Overlap | Ones (input = 100 %) |
|---|---|---|---|---|---|
| 0 | 2 | 3 | 1 sample longer | 0.999 | 150% |
| 1 | 4 | 3 | 1 sample shorter | 0.922 | 53% |
| 2 | 4 | 4 | unchanged | 0.768 | 77% |
| 3 | 6 | 5 | 1 sample shorter | 0.945 | 48% |
| 4 | 7 | 5 | 2 samples shorter | 0.742 | 30% |
| 5 | 8 | 8 | unchanged | 0.948 | 95% |
| 6 | 9 | 9 | unchanged | 0.706 | 71% |
| 7 | 10 | 10 | unchanged | 0.708 | 71% |
| 8 | 12 | 11 | 1 sample shorter | 0.688 | 56% |
| 9 | 13 | 12 | 1 sample shorter | 0.734 | 45% |
| 10 | – | – | not the input | 0.395 | 21% |
| 11 | 15 | 13 | 2 samples shorter | 0.779 | 19% |
| 12 | 16 | 14 | 2 samples shorter | 0.714 | 18% |
| 13 | 17 | 15 | 2 samples shorter | 0.539 | 13% |
| 14 | – | – | not the input | 0.374 | 9% |
| 15 | – | – | not the input | 0.282 | 7% |
| 16 | – | – | not the input | 0.258 | 5% |
| 17 | – | – | not the input | 0.299 | 4% |
| 18 | – | – | not the input | 0.187 | 2% |
| 19 | – | – | not the input | 0.134 | 2% |
| 20 | – | – | not the input | 0.087 | 1% |
| 21 | – | – | not the input | 0.074 | 1% |
| 22 | – | – | not the input | 0.036 | 0% |
| 23 | – | – | not the input | 0.062 | 0% |

- Exact delayed copies of the input (equal lags, overlap of at least 0.99): 0 of 24 nodes.
- Nodes that still have at least half of the input's ones: 7 of 24; the last of them is node 8.
- One hop takes 1.15 samples (24.0 ns): the slope of the rise lags over the 4 nodes that follow the input (overlap of at least 0.8).
