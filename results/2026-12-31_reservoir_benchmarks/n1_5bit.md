# XOR time-delay reservoirs, variant n1, board C: 32 words of 5 bits, 60 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 8 (146 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 97%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| node 0: input + own after 17 el. (9 buf.), own after 18 el. (9 buf.) | 8% | 0.000 | 438 ns | 0 ns | 104 ns | 97%, 97% |
| node 1: input + own after 48 el. (24 buf.), own after 49 el. (24 buf.) | 7% | 0.000 | 146 ns | 0 ns | 250 ns | 97%, 97% |
