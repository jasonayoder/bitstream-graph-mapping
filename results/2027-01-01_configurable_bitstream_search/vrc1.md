# Search over reservoir wirings: summary

582 measurements of 510 networks of 24 nodes in 2.0 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 0.91, median 5.10, highest 8.85.
- Best so far (mean of a network's measurements) after 25: 9.8, 50: 11.4, 100: 13.9, 200: 15.2, 400: 17.9, at the end: 18.44.
- Mutated networks scoring above the best random one: 89%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0478 | 1 | 18.44 (18.44–18.44) | 6.3 / 8.8 / 3.1 / 0.3 | 45.0 | 0.25 % |
| e0492 | 2 | 18.43 (18.42–18.45) | 6.3 / 8.8 / 3.1 / 0.2 | 44.8 | 0.27 % |
| e0458 | 2 | 18.42 (18.35–18.49) | 6.1 / 8.6 / 3.6 / 0.2 | 43.4 | 0.27 % |
| e0499 | 2 | 18.42 (18.37–18.46) | 6.0 / 8.5 / 3.6 / 0.2 | 42.8 | 0.25 % |

## Line of descent of e0478

37 steps from the random network e0006 (8.85): 8.9 → 9.3 → 10.2 → 10.5 → 11.4 → 12.3 → 12.5 → 12.5 → 12.3 → 13.7 → 13.9 → 13.8 → 14.4 → 14.4 → 14.6 → 14.9 → 15.0 → 15.2 → 15.2 → 15.2 → 15.4 → 15.5 → 15.8 → 15.8 → 16.1 → 16.3 → 17.8 → 17.9 → 17.8 → 17.9 → 18.0 → 18.1 → 18.1 → 18.3 → 18.4 → 18.4 → 18.4 → 18.4.
Mutations on the way: 34 × source, 15 × input, 12 × function.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 3.2 | 19.5 | 1.2 | 17.4 | 16.2 |
| final parents (mean of 4) | 6.5 | 10.5 | 11.0 | 2.5 | 14.0 | 16.2 |
