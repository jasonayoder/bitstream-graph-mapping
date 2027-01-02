# Search over reservoir wirings: summary

584 measurements of 512 networks of 24 nodes in 2.0 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 1.05, median 4.22, highest 8.19.
- Best so far (mean of a network's measurements) after 25: 8.2, 50: 9.0, 100: 10.2, 200: 10.9, 400: 11.7, at the end: 14.08.
- Mutated networks scoring above the best random one: 76%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0511 | 1 | 14.08 (14.08–14.08) | 6.5 / 6.5 / 1.1 / 0.0 | 29.5 | 0.00 % |
| e0485 | 2 | 14.04 (14.02–14.06) | 6.5 / 6.4 / 1.1 / 0.0 | 29.5 | 0.00 % |
| e0477 | 1 | 14.03 (14.03–14.03) | 6.5 / 6.8 / 0.7 / 0.0 | 28.4 | 0.00 % |
| e0493 | 1 | 14.03 (14.03–14.03) | 6.5 / 6.8 / 0.7 / 0.0 | 28.4 | 0.00 % |

## Line of descent of e0511

45 steps from the random network e0011 (8.19): 8.2 → 8.2 → 8.3 → 9.0 → 9.0 → 10.0 → 10.2 → 10.2 → 10.7 → 10.7 → 10.7 → 10.8 → 10.8 → 10.8 → 10.8 → 10.8 → 10.8 → 10.9 → 10.9 → 10.9 → 10.9 → 10.9 → 11.5 → 11.6 → 11.6 → 11.6 → 11.6 → 11.6 → 11.7 → 11.7 → 11.7 → 11.9 → 11.9 → 11.9 → 11.9 → 12.3 → 13.8 → 13.9 → 14.0 → 14.0 → 14.0 → 14.0 → 14.0 → 14.0 → 14.0 → 14.1.
Mutations on the way: 49 × source, 18 × function, 11 × input.

## What the networks are made of

| | Input nodes | of these plain (only pass the input bit on) | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 0.0 | 3.6 | 19.6 | 0.8 | 17.5 | 15.1 |
| final parents (mean of 4) | 4.5 | 0.0 | 5.0 | 17.0 | 2.0 | 18.5 | 19.0 |
