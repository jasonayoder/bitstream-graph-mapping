# XOR time-delay reservoirs, variant n9, board C: 64 words of 6 bits, 60 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 9 (167 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 98%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| all 29 nodes of the network | 5% | 0.000 | 438 ns | 0 ns | 104 ns | 98%, 98% |
