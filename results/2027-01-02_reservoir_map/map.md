# Search over reservoir wirings: summary

2196 measurements of 2075 networks of 24 nodes in 8.0 hours. Score: strict processing capacity (a strict capacity is at most 24, the number of signals).

- Random start (12 networks): lowest 1.69, median 4.20, highest 7.22.
- Best so far (mean of a network's measurements) after 25: 7.2, 50: 9.4, 100: 13.9, 200: 15.0, 400: 15.9, at the end: 18.04.
- Mutated networks scoring above the best random one: 66%.

| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | Windowed | Repeats differ |
|---|---|---|---|---|---|
| e2032 | 2 | 18.04 (18.02–18.06) | 6.3 / 7.4 / 4.1 / 0.2 | 35.4 | 0.05 % |
| e1457 | 2 | 17.99 (17.98–18.00) | 6.4 / 7.4 / 3.9 / 0.2 | 35.1 | 0.04 % |
| e1823 | 2 | 17.97 (17.96–17.99) | 5.0 / 7.0 / 4.7 / 1.4 | 52.2 | 0.09 % |
| e1895 | 1 | 17.89 (17.89–17.89) | 6.8 / 6.8 / 3.8 / 0.5 | 33.6 | 0.44 % |

## Line of descent of e2032

11 steps from the random network e0001 (4.49): 4.5 → 5.0 → 6.0 → 6.0 → 6.0 → 6.0 → 14.4 → 14.6 → 15.6 → 16.4 → 18.0 → 18.0.
Mutations on the way: 13 × source, 4 × function, 2 × input.

## What the networks are made of

| | Input nodes | of these plain (only pass the input bit on) | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|---|
| random start (mean of 12) | 4.0 | 0.0 | 3.4 | 18.9 | 1.7 | 19.6 | 14.5 |
| final parents (mean of 4) | 6.8 | 0.0 | 1.0 | 23.0 | 0.0 | 14.8 | 18.0 |

## Repeat measurements of rebuilt networks (fresh sequences, `measure_res.py`)

| Network | Kind | Board | Measurements | Strict capacity: mean (range) | Windowed | Repeats differ |
|---|---|---|---|---|---|---|
| e0582 | other | C | 5 | 5.52 (5.47–5.55) | 14.1 | 16.28 % |
| e1213 | other | C | 5 | 10.99 (10.98–11.00) | 28.0 | 0.02 % |
| e1457 | final parent | C | 5 | 18.02 (17.95–18.09) | 35.1 | 0.06 % |
| e1781 | other | C | 5 | 17.02 (16.97–17.06) | 39.6 | 0.09 % |
| e1823 | final parent | C | 5 | 17.87 (17.81–17.97) | 51.8 | 0.14 % |
| e1999 | other | C | 5 | 17.37 (17.33–17.41) | 31.4 | 0.05 % |
| e2032 | final parent | C | 5 | 18.09 (18.04–18.12) | 35.4 | 0.04 % |
| e2047 | other | C | 5 | 17.34 (17.29–17.39) | 40.0 | 0.13 % |
| e2067 | other | C | 5 | 16.77 (16.62–16.86) | 43.5 | 0.37 % |

## The map (MAP-Elites): memory against nonlinear processing

90 cells filled. Per value of the memory capacity (order 1, rounded down): the highest nonlinear capacity (orders 2 to 4) reached, and that cell's network.

| Memory capacity | Highest nonlinear capacity | Network | Total |
|---|---|---|---|
| 0–1 | 4–5 | e0582 | 5.5 |
| 1–2 | 8–9 | e1213 | 11.0 |
| 2–3 | 14–15 | e2067 | 16.8 |
| 3–4 | 13–14 | e2047 | 17.3 |
| 4–5 | 13–14 | e1823 | 18.0 |
| 5–6 | 11–12 | e1781 | 17.0 |
| 6–7 | 11–12 | e2032 | 18.0 |
| 7–8 | 10–11 | e1999 | 17.4 |

What these networks are made of:

| Network (memory capacity) | Input nodes | of these plain (only pass the input bit on) | Copy functions | AND / OR types | XOR | Nodes in feedback loops | Two-bit delays (of 48) |
|---|---|---|---|---|---|---|---|
| e0582 (0–1) | 6.0 | 0.0 | 6.0 | 15.0 | 3.0 | 20.0 | 18.0 |
| e1213 (1–2) | 6.0 | 0.0 | 1.0 | 23.0 | 0.0 | 17.0 | 19.0 |
| e2067 (2–3) | 8.0 | 0.0 | 3.0 | 21.0 | 0.0 | 16.0 | 17.0 |
| e2047 (3–4) | 6.0 | 0.0 | 3.0 | 21.0 | 0.0 | 17.0 | 18.0 |
| e1823 (4–5) | 8.0 | 0.0 | 1.0 | 23.0 | 0.0 | 17.0 | 18.0 |
| e1781 (5–6) | 6.0 | 0.0 | 1.0 | 23.0 | 0.0 | 17.0 | 20.0 |
| e2032 (6–7) | 6.0 | 0.0 | 1.0 | 23.0 | 0.0 | 14.0 | 18.0 |
| e1999 (7–8) | 6.0 | 0.0 | 2.0 | 22.0 | 0.0 | 17.0 | 18.0 |
