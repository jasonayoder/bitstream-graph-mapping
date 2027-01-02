# Search over reservoir wirings: summary

582 measurements of 510 networks of 24 nodes in 2.0 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 2.55, median 5.29, highest 8.24.
- Best so far (mean of a network's measurements) after 25: 8.3, 50: 9.4, 100: 10.8, 200: 13.6, 400: 15.7, at the end: 16.22.
- Mutated networks scoring above the best random one: 81%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0498 | 2 | 16.22 (16.17–16.26) | 5.2 / 7.1 / 3.0 / 1.0 | 40.1 | 0.08 % |
| e0491 | 2 | 16.17 (16.06–16.27) | 5.2 / 7.2 / 2.9 / 0.8 | 39.1 | 0.12 % |
| e0479 | 2 | 16.12 (16.09–16.16) | 5.2 / 7.3 / 2.9 / 0.7 | 39.0 | 0.12 % |
| e0488 | 2 | 16.11 (16.07–16.14) | 5.2 / 7.2 / 2.9 / 0.7 | 39.0 | 0.14 % |

## Line of descent of e0498

39 steps from the random network e0011 (8.24): 8.2 → 8.2 → 8.3 → 9.6 → 10.0 → 10.0 → 10.0 → 10.8 → 10.5 → 11.5 → 11.9 → 12.1 → 12.2 → 12.3 → 12.9 → 13.3 → 13.3 → 13.4 → 13.5 → 13.6 → 15.1 → 15.2 → 15.2 → 15.3 → 15.3 → 15.4 → 15.4 → 15.5 → 15.6 → 15.6 → 15.7 → 15.7 → 15.7 → 15.7 → 15.9 → 16.1 → 16.0 → 16.1 → 16.2 → 16.2.
Mutations on the way: 37 × source, 16 × input, 12 × function.

## What the networks are made of

| | Input nodes | of these plain (only pass the input bit on) | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 0.0 | 3.6 | 19.6 | 0.8 | 17.5 | 15.1 |
| final parents (mean of 4) | 6.2 | 0.0 | 3.0 | 18.8 | 2.2 | 18.0 | 18.5 |
