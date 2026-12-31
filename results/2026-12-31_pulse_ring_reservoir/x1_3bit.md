# XOR time-delay reservoirs, variant x1, board C: 8 words of 3 bits, 100 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 6 (104 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 88%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| reservoir 0 (20, 7 el.; 0, 0 buf.) | 49% | 0.000 | 1021 ns | 354 ns | 479 ns | 55%, 88% |
| reservoir 1 (8, 11 el.; 0, 0 buf.) | 45% | 0.000 | 646 ns | 229 ns | 333 ns | 85%, 87% |
| reservoir 2 (17, 18 el.; 0, 0 buf.) | 53% | 0.000 | 1479 ns | 604 ns | 833 ns | 20%, 84% |
| reservoir 3 (13, 9 el.; 0, 0 buf.) | 50% | 0.000 | 1146 ns | 604 ns | 667 ns | 45%, 89% |
