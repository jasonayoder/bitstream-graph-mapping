# Search over reservoir wirings: summary

1090 measurements of 1023 networks of 48 nodes in 6.0 hours. Score: −log10 of the symbol error rate.

- Random start (12 networks): lowest 0.13, median 0.17, highest 0.46.
- Best so far (mean of a network's measurements) after 25: 0.6, 50: 0.7, 100: 0.8, 200: 1.1, 400: 1.2, at the end: 1.47.
- Mutated networks scoring above the best random one: 92%.
- As symbol error rates: random start 35.1 % to 74.3 %; best so far after 25: 23.4 %, 50: 21.2 %, 100: 15.3 %, 200: 8.2 %, 400: 6.7 %, 800: 4.2 %, at the end: 3.4 %.
- Yardsticks on the same input stretches (means over all measurements): the input bits of the last steps alone 0.42 %, a linear equaliser on the unquantised signal 0.30 %, the software bound 0.15 %.

| Final parent | Measurements | Score (mean; range) | Symbol error rate | Input bits alone | Software bound | Linear equaliser, real input |
|---|---|---|---|---|---|---|
| e0925 | 3 | 1.47 (1.45–1.49) | 0.0340 | 0.0039 | 0.0012 | 0.0027 |
| e0922 | 2 | 1.46 (1.46–1.47) | 0.0343 | 0.0047 | 0.0014 | 0.0030 |
| e0989 | 1 | 1.46 (1.46–1.46) | 0.0343 | 0.0047 | 0.0018 | 0.0035 |
| e1009 | 2 | 1.46 (1.44–1.49) | 0.0344 | 0.0039 | 0.0013 | 0.0029 |

## Line of descent of e0925

48 steps from the random network e0001 (0.45): 0.4 → 0.5 → 0.5 → 0.5 → 0.6 → 0.7 → 0.7 → 0.7 → 0.8 → 0.8 → 0.8 → 0.8 → 0.8 → 0.8 → 0.8 → 0.8 → 0.8 → 1.0 → 1.0 → 1.1 → 1.1 → 1.1 → 1.1 → 1.1 → 1.1 → 1.1 → 1.2 → 1.2 → 1.2 → 1.2 → 1.2 → 1.2 → 1.2 → 1.2 → 1.2 → 1.3 → 1.3 → 1.3 → 1.3 → 1.3 → 1.3 → 1.3 → 1.4 → 1.4 → 1.4 → 1.4 → 1.4 → 1.5 → 1.5.
Mutations on the way: 38 × source, 20 × input, 18 × function.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 96) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 8.0 | 6.7 | 37.6 | 3.8 | 36.2 | 30.2 |
| final parents (mean of 4) | 16.0 | 6.0 | 41.8 | 0.2 | 37.0 | 38.0 |

## Repeat measurements of rebuilt networks (fresh sequences, `measure_res.py`)

| Network | Kind | Board | Measurements | Symbol error rate: mean (range) | Input bits alone | Software bound | Linear equaliser, real input |
|---|---|---|---|---|---|---|---|
| e0000 | random start | C | 5 | 0.6580 (0.6499–0.6682) | 0.0041 | 0.0015 | 0.0028 |
| e0001 | random start | C | 5 | 0.3610 (0.3531–0.3656) | 0.0045 | 0.0014 | 0.0032 |
| e0922 | final parent | C | 5 | 0.0360 (0.0344–0.0371) | 0.0042 | 0.0016 | 0.0035 |
| e0925 | final parent | C | 5 | 0.0349 (0.0336–0.0358) | 0.0043 | 0.0011 | 0.0027 |
| e0989 | final parent | C | 5 | 0.0343 (0.0318–0.0364) | 0.0041 | 0.0014 | 0.0029 |
| e1009 | final parent | C | 5 | 0.0351 (0.0338–0.0364) | 0.0038 | 0.0012 | 0.0027 |
