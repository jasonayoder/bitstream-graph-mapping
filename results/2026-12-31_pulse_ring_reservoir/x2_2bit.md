# XOR time-delay reservoirs, variant x2, board C: 4 words of 2 bits, 100 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 5 (83 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 75%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| reservoir 0 (20, 7 el.; 0, 0 buf.) | 51% | 0.000 | 833 ns | 438 ns | 562 ns | 66%, 72% |
| reservoir 1 (20, 7 el.; 5, 2 buf.) | 12% | 0.000 | 896 ns | 417 ns | 583 ns | 62%, 75% |
| reservoir 2 (20, 7 el.; 10, 4 buf.) | 7% | 0.000 | 479 ns | 188 ns | 375 ns | 75%, 75% |
| reservoir 3 (20, 7 el.; 20, 7 buf.) | 4% | 0.000 | 312 ns | 125 ns | 146 ns | 75%, 75% |
