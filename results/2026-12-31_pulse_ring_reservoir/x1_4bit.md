# XOR time-delay reservoirs, variant x1, board C: 16 words of 4 bits, 100 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 5 (83 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 94%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| 0: 20, 7; 0, 0 | 49% | 0.000 | 1042 ns | 312 ns | 458 ns | 68%, 94% |
| 1: 8, 11; 0, 0 | 45% | 0.000 | 625 ns | 146 ns | 292 ns | 92%, 94% |
| 2: 17, 18; 0, 0 | 52% | 0.000 | 1271 ns | 438 ns | 667 ns | 44%, 90% |
| 3: 13, 9; 0, 0 | 50% | 0.000 | 1104 ns | 562 ns | 646 ns | 54%, 95% |
