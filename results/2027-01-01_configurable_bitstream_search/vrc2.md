# Search over reservoir wirings: summary

582 measurements of 510 networks of 24 nodes in 2.0 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 1.53, median 5.10, highest 8.09.
- Best so far (mean of a network's measurements) after 25: 10.8, 50: 11.6, 100: 12.4, 200: 13.0, 400: 15.8, at the end: 16.67.
- Mutated networks scoring above the best random one: 87%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0462 | 7 | 16.67 (16.52–16.78) | 6.2 / 8.2 / 1.7 / 0.5 | 35.2 | 0.18 % |
| e0480 | 2 | 16.54 (16.43–16.64) | 5.8 / 8.2 / 1.9 / 0.7 | 35.6 | 0.23 % |
| e0477 | 1 | 16.54 (16.54–16.54) | 5.8 / 8.1 / 1.9 / 0.7 | 35.5 | 0.19 % |
| e0507 | 1 | 16.53 (16.53–16.53) | 5.8 / 8.1 / 1.9 / 0.8 | 35.6 | 0.25 % |

## Line of descent of e0462

41 steps from the random network e0006 (8.00): 8.0 → 8.0 → 9.8 → 10.8 → 10.9 → 10.9 → 11.2 → 11.6 → 11.7 → 11.7 → 12.0 → 11.9 → 12.4 → 12.3 → 12.6 → 12.7 → 12.6 → 13.0 → 13.0 → 13.0 → 13.6 → 13.5 → 14.2 → 14.1 → 14.3 → 14.2 → 14.3 → 14.3 → 14.3 → 14.3 → 15.1 → 15.7 → 15.7 → 15.7 → 15.8 → 15.8 → 16.0 → 16.1 → 16.1 → 16.3 → 16.4 → 16.7.
Mutations on the way: 40 × source, 19 × function, 5 × input.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 3.2 | 19.5 | 1.2 | 17.4 | 16.2 |
| final parents (mean of 4) | 7.8 | 6.0 | 14.0 | 4.0 | 12.2 | 16.0 |
