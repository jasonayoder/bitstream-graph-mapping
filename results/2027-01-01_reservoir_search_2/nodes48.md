# Search over reservoir wirings: summary

826 measurements of 775 networks of 48 nodes in 5.0 hours. Score: strict processing capacity (a strict capacity is at most 48, the number of signals).

- Random start (12 networks): lowest 2.87, median 6.46, highest 13.18.
- Best so far (mean of a network's measurements) after 25: 13.2, 50: 16.9, 100: 19.1, 200: 25.2, 400: 28.5, at the end: 30.94.
- Mutated networks scoring above the best random one: 94%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0744 | 3 | 30.94 (30.84–31.03) | 5.8 / 12.0 / 9.5 / 3.6 | 66.5 | 0.25 % |
| e0688 | 5 | 30.87 (30.56–30.97) | 5.9 / 12.5 / 9.4 / 3.1 | 65.9 | 0.15 % |
| e0771 | 1 | 30.83 (30.83–30.83) | 5.8 / 12.0 / 9.5 / 3.6 | 66.1 | 0.22 % |
| e0727 | 1 | 30.82 (30.82–30.82) | 5.8 / 11.9 / 9.4 / 3.7 | 65.4 | 0.26 % |

## Line of descent of e0744

31 steps from the random network e0009 (13.18): 13.2 → 13.2 → 15.9 → 16.9 → 17.0 → 18.1 → 19.1 → 19.8 → 20.7 → 20.9 → 21.7 → 22.0 → 23.4 → 23.4 → 23.9 → 25.0 → 25.2 → 27.9 → 27.3 → 27.9 → 28.2 → 28.4 → 29.0 → 29.5 → 29.5 → 29.6 → 29.8 → 30.0 → 29.9 → 30.9 → 30.8 → 30.9.
Mutations on the way: 28 × source, 14 × input, 9 × function.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 96) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 8.0 | 6.7 | 37.6 | 3.8 | 36.2 | 30.2 |
| final parents (mean of 4) | 16.0 | 4.0 | 41.8 | 2.2 | 36.0 | 26.0 |

## Repeat measurements of rebuilt networks (fresh sequences, `measure_res.py`)

| Network | Kind | Board | Measurements | Strict capacity: mean (range) | Windowed | Repeats differ |
|---|---|---|---|---|---|---|
| e0006 | random start | C | 5 | 7.64 (7.59–7.69) | 20.2 | 2.49 % |
| e0009 | random start | C | 5 | 13.19 (13.15–13.23) | 35.1 | 0.03 % |
| e0688 | final parent | C | 5 | 31.01 (30.93–31.10) | 66.0 | 0.12 % |
| e0727 | final parent | C | 5 | 30.72 (30.68–30.78) | 65.4 | 0.24 % |
| e0744 | final parent | C | 5 | 30.85 (30.70–30.93) | 66.5 | 0.24 % |
| e0771 | final parent | C | 5 | 30.90 (30.82–30.97) | 66.2 | 0.24 % |
