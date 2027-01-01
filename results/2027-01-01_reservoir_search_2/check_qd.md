# Search over reservoir wirings: summary

47 measurements of 45 networks of 24 nodes in 0.2 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 1.70, median 4.18, highest 7.20.
- Best so far (mean of a network's measurements) after 25: 7.2, at the end: 9.49.
- Mutated networks scoring above the best random one: 29%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e0041 | 1 | 9.49 (9.49–9.49) | 3.6 / 4.5 / 1.3 / 0.1 | 24.5 | 0.32 % |
| e0040 | 1 | 8.01 (8.01–8.01) | 4.1 / 2.2 / 1.7 / 0.0 | 19.9 | 0.01 % |
| e0039 | 1 | 7.98 (7.98–7.98) | 4.2 / 1.5 / 2.2 / 0.0 | 19.3 | 0.03 % |
| e0035 | 2 | 7.95 (7.93–7.97) | 1.0 / 4.6 / 1.4 / 1.0 | 22.6 | 0.06 % |

## Line of descent of e0041

2 steps from the random network e0004 (6.16): 6.2 → 6.6 → 9.5.
Mutations on the way: 2 × function, 2 × source, 1 × input.

## What the networks are made of

| | Input nodes | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 3.4 | 18.9 | 1.7 | 19.6 | 14.5 |
| final parents (mean of 4) | 4.8 | 5.0 | 15.0 | 4.0 | 16.2 | 18.2 |

## The map (MAP-Elites): memory against nonlinear processing

18 cells filled. Per value of the memory capacity (order 1, rounded down): the highest nonlinear capacity (orders 2 to 4) reached, and that cell's network.

| Memory capacity | Highest nonlinear capacity | Network | Total |
|---|---|---|---|
| 0–1 | 6–7 | e0035 | 8.0 |
| 1–2 | 3–4 | e0025 | 4.5 |
| 2–3 | 4–5 | e0011 | 6.8 |
| 3–4 | 5–6 | e0041 | 9.5 |
| 4–5 | 3–4 | e0040 | 8.0 |
