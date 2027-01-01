# Search over reservoir wirings: summary

60 measurements of 53 networks of 24 nodes in 0.2 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 0.91, median 5.09, highest 8.89.
- Best so far (mean of a network's measurements) after 25: 9.9, 50: 11.4, at the end: 11.38.
- Mutated networks scoring above the best random one: 69%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0050 | 1 | 11.38 (11.38–11.38) | 5.2 / 3.6 / 2.4 / 0.3 | 22.8 | 0.22 % |
| e0043 | 2 | 11.36 (11.28–11.44) | 5.2 / 3.6 / 2.3 / 0.3 | 22.7 | 0.21 % |
| e0044 | 1 | 11.35 (11.35–11.35) | 5.2 / 3.6 / 2.3 / 0.2 | 22.1 | 0.24 % |
| e0049 | 1 | 11.35 (11.35–11.35) | 5.2 / 3.6 / 2.2 / 0.2 | 22.2 | 0.25 % |

## Line of descent of e0050

7 steps from the random network e0006 (8.89): 8.9 → 8.9 → 9.5 → 10.2 → 10.6 → 10.5 → 11.4 → 11.4.
Mutations on the way: 6 × source, 4 × input, 2 × function.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 3.2 | 19.5 | 1.2 | 17.4 | 16.2 |
| final parents (mean of 4) | 8.0 | 9.5 | 12.5 | 2.0 | 11.5 | 14.0 |
