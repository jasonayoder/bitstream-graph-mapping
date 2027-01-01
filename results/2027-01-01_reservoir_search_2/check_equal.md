# Search over reservoir wirings: summary

64 measurements of 57 networks of 24 nodes in 0.2 hours. Score: −log10 of the symbol error rate.

- Random start (10 networks): lowest 0.13, median 0.17, highest 0.23.
- Best so far (mean of a network's measurements) after 25: 0.3, 50: 0.3, at the end: 0.51.
- Mutated networks scoring above the best random one: 67%.

| Final parent | Measurements | Score (mean; range) | Symbol error rate | Input bits alone | Software bound | Linear equaliser, real input |
|---|---|---|---|---|---|---|
| e0065 | 1 | 0.51 (0.51–0.51) | 0.3056 | 0.0044 | 0.0016 | 0.0025 |
| e0059 | 2 | 0.50 (0.48–0.51) | 0.3199 | 0.0040 | 0.0014 | 0.0026 |
| e0064 | 1 | 0.49 (0.49–0.49) | 0.3248 | 0.0042 | 0.0016 | 0.0032 |
| e0066 | 1 | 0.42 (0.42–0.42) | 0.3788 | 0.0032 | 0.0012 | 0.0023 |

## Line of descent of e0065

7 steps from the random network e0011 (0.23): 0.2 → 0.2 → 0.3 → 0.3 → 0.3 → 0.3 → 0.5 → 0.5.
Mutations on the way: 8 × source, 3 × function, 1 × input.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 10) | 4.0 | 2.6 | 20.1 | 1.3 | 19.6 | 14.0 |
| final parents (mean of 4) | 4.0 | 1.0 | 22.8 | 0.2 | 20.0 | 12.0 |
