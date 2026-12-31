# XOR time-delay reservoirs, variant n9, board C: 256 words of 8 bits, 30 trials each

One sample = 20.8 ns. The word (with its header bit) ends at sample 11 (208 ns). Distance window 5 samples; classifier window 24 samples (500 ns); chance error 100%.

| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |
|---|---|---|---|---|---|---|
| all 29 nodes of the network | 6% | 0.000 | 604 ns | 0 ns | 42 ns | 100%, 100% |
