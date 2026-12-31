# XOR time-delay reservoirs, variant x1, board C: 16 words of 4 bits, 100 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 7 (125 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 94%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| reservoir 0 (20, 7 el.; 0, 0 buf.) | 49% | 0.000 | 1042 ns | 271 ns | 417 ns | 68%, 94% |
| reservoir 1 (8, 11 el.; 0, 0 buf.) | 45% | 0.000 | 625 ns | 104 ns | 250 ns | 92%, 94% |
| reservoir 2 (17, 18 el.; 0, 0 buf.) | 52% | 0.000 | 1271 ns | 396 ns | 625 ns | 44%, 90% |
| reservoir 3 (13, 9 el.; 0, 0 buf.) | 50% | 0.000 | 1104 ns | 521 ns | 604 ns | 54%, 95% |
