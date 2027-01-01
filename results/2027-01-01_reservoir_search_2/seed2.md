# Search over reservoir wirings: summary

748 measurements of 702 networks of 24 nodes in 3.0 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 1.40, median 4.02, highest 13.68.
- Best so far (mean of a network's measurements) after 25: 16.0, 50: 17.2, 100: 18.8, 200: 19.7, 400: 20.4, at the end: 20.83.
- Mutated networks scoring above the best random one: 85%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0561 | 5 | 20.83 (20.67–20.92) | 6.2 / 8.0 / 6.2 / 0.5 | 45.8 | 0.39 % |
| e0655 | 1 | 20.83 (20.83–20.83) | 6.1 / 8.6 / 5.8 / 0.3 | 45.6 | 0.33 % |
| e0699 | 1 | 20.83 (20.83–20.83) | 6.1 / 8.6 / 5.8 / 0.3 | 45.5 | 0.35 % |
| e0581 | 3 | 20.83 (20.78–20.85) | 6.1 / 8.6 / 5.8 / 0.3 | 45.7 | 0.34 % |

## Line of descent of e0561

16 steps from the random network e0004 (13.68): 13.7 → 15.4 → 16.0 → 16.6 → 17.2 → 17.1 → 18.8 → 19.6 → 19.7 → 19.7 → 20.3 → 20.4 → 20.5 → 20.7 → 20.7 → 20.7 → 20.8.
Mutations on the way: 10 × function, 8 × input, 8 × source.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 4.0 | 18.0 | 2.0 | 17.0 | 15.6 |
| final parents (mean of 4) | 8.0 | 11.8 | 12.2 | 0.0 | 11.0 | 8.0 |

## Repeat measurements of rebuilt networks (fresh sequences, `measure_res.py`)

| Network | Kind | Board | Measurements | Strict capacity: mean (range) | Windowed | Repeats differ |
|---|---|---|---|---|---|---|
| e0002 | random start | C | 5 | 4.76 (4.63–4.91) | 9.9 | 2.92 % |
| e0004 | random start | C | 5 | 13.72 (13.63–13.82) | 21.1 | 0.39 % |
| e0561 | final parent | C | 5 | 20.78 (20.65–20.88) | 45.6 | 0.32 % |
| e0581 | final parent | C | 5 | 20.81 (20.76–20.87) | 45.6 | 0.31 % |
| e0655 | final parent | C | 5 | 20.83 (20.74–20.88) | 45.6 | 0.32 % |
| e0699 | final parent | C | 5 | 20.84 (20.82–20.87) | 45.7 | 0.32 % |
