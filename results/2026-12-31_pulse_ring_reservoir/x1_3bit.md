# XOR time-delay reservoirs, variant x1, board C: 8 words of 3 bits, 100 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 5 (83 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 88%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| 0: 20, 7; 0, 0 | 49% | 0.000 | 1021 ns | 375 ns | 500 ns | 55%, 88% |
| 1: 8, 11; 0, 0 | 45% | 0.000 | 646 ns | 250 ns | 354 ns | 85%, 87% |
| 2: 17, 18; 0, 0 | 53% | 0.000 | 1479 ns | 625 ns | 854 ns | 20%, 84% |
| 3: 13, 9; 0, 0 | 50% | 0.000 | 1146 ns | 625 ns | 688 ns | 45%, 89% |
