# Search over reservoir wirings: summary

687 measurements of 645 networks in 3.0 hours. Score: strict processing capacity (at most 24).

- Random start (12 networks): lowest 1.65, median 4.21, highest 7.28.
- Best so far (mean of a network's measurements) after 25: 8.0, 50: 12.2, 100: 14.0, 200: 17.2, 400: 19.2, at the end: 19.65.
- Mutated networks scoring above the best random one: 94%.

| Final parent | Measurements | Strict capacity (mean; range) | By order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0643 | 1 | 19.65 (19.65–19.65) | 6.1 / 7.9 / 4.2 / 1.5 | 43.2 | 0.41 % |
| e0633 | 2 | 19.57 (19.53–19.61) | 6.1 / 7.9 / 4.2 / 1.4 | 42.9 | 0.46 % |
| e0597 | 3 | 19.53 (19.44–19.61) | 6.1 / 7.5 / 4.4 / 1.5 | 42.3 | 0.51 % |
| e0571 | 3 | 19.52 (19.51–19.53) | 6.1 / 7.5 / 4.4 / 1.5 | 42.2 | 0.48 % |

## Line of descent of e0643

33 steps from the random network e0008 (7.28): 7.3 → 6.7 → 7.8 → 8.0 → 8.0 → 12.2 → 12.7 → 12.9 → 12.8 → 13.0 → 13.7 → 13.8 → 14.0 → 14.9 → 16.0 → 15.9 → 16.5 → 16.9 → 17.1 → 17.2 → 17.0 → 17.2 → 18.1 → 18.2 → 18.4 → 18.9 → 18.5 → 19.0 → 19.2 → 19.4 → 19.5 → 19.5 → 19.6 → 19.7.
Mutations on the way: 21 × source, 16 × function, 13 × input.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 3.4 | 18.9 | 1.7 | 19.6 | 14.5 |
| final parents (mean of 4) | 8.0 | 7.5 | 14.0 | 2.5 | 11.0 | 20.0 |

## Repeat measurements of rebuilt networks (fresh sequences)

| Network | Kind | Measurements | Strict capacity: mean (range) | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0643 | final parent | 5 | 19.53 (19.47–19.63) | 42.8 | 0.45 % |
| e0633 | final parent | 5 | 19.60 (19.51–19.71) | 42.9 | 0.41 % |
| e0597 | final parent | 5 | 19.42 (19.26–19.52) | 42.2 | 0.47 % |
| e0571 | final parent | 5 | 19.41 (19.35–19.48) | 42.1 | 0.53 % |
| e0008 | random start | 3 | 7.26 (7.21–7.31) | 21.6 | 0.23 % |
| e0011 | random start | 3 | 6.79 (6.76–6.82) | 22.4 | 0.12 % |
| e0003 | random start | 3 | 6.49 (6.46–6.51) | 19.3 | 0.25 % |
