# XOR time-delay reservoirs, variant x1, board C: 4 words of 2 bits, 60 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 5 (83 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 75%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| 0: 20, 7; 0, 0 | 49% | 0.000 | 1000 ns | 521 ns | 542 ns | 62%, 80% |
| 1: 8, 11; 0, 0 | 46% | 0.000 | 646 ns | 333 ns | 354 ns | 77%, 70% |
| 2: 17, 18; 0, 0 | 54% | 0.000 | 1438 ns | 667 ns | 708 ns | 18%, 72% |
| 3: 13, 9; 0, 0 | 52% | 0.000 | 1062 ns | 667 ns | 667 ns | 57%, 70% |
