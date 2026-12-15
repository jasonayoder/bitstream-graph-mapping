# Node probe of `results/2026-12-05_hw_varmax_noinput_clockless` (WORKLOG item 18)

Output node (6, 0); cone 8 nodes; controls [(4, 0), (0, 7)]; tap pin 18.

## A — the signal at each node (output moved there; ADC1 and edges on pin 27)

| Node | Class | ADC variance (var10k) | ADC mean (mV) | Edges per ms | Duty | Edge rate spread over repeats (CV) |
|---|---|---|---|---|---|---|
| (6, 0) (evolved output) | core | 812 ± 19 | 1735 | 17,593 | 0.714 | 0.24 % |
| (5, 0) | dead | 800 ± 22 | 1771 | 17,522 | 0.722 | 0.20 % |
| (5, 1) | dead | 1 ± 0 | 4 | 0 | 0.000 | 0.00 % |
| (5, 2) | dead | 113 ± 3 | 1997 | 20,257 | 0.586 | 1.40 % |
| (5, 3) | dead | 1 ± 0 | 4 | 0 | 0.000 | 0.00 % |
| (6, 1) | dead | 801 ± 18 | 1625 | 17,405 | 0.692 | 0.28 % |
| (6, 3) | dead | 1 ± 0 | 4 | 0 | 0.000 | 0.00 % |
| (7, 0) | core | 794 ± 18 | 1813 | 17,385 | 0.732 | 0.21 % |
| (4, 0) | control | 0 ± 0 | 3300 | 0 | 1.000 | 0.00 % |
| (0, 7) | control | 1 ± 0 | 4 | 0 | 0.000 | 0.00 % |

## B — what an extra wire from the node to pin 18 does to the evolved output (pin 27)

Change against the interleaved original; an effect needs q < 0.05 and a change larger than every sham (largest sham: var10k 0.64 %, edges 0.23 %).

| Node | Class | Δ ADC variance | q | Δ edges per ms | q | Δ duty | Effect |
|---|---|---|---|---|---|---|---|
| (5, 0) | dead | -1.99 % | 0.011 | +0.50 % | 0.000 | +0.98 % | var10k, edges_per_ms |
| (5, 1) | dead | +0.43 % | 0.531 | -0.07 % | 0.393 | +0.10 % | — |
| (5, 2) | dead | +0.45 % | 0.563 | +0.21 % | 0.004 | +0.02 % | — |
| (5, 3) | dead | +0.80 % | 0.269 | +0.03 % | 0.686 | +0.09 % | — |
| (6, 0) | core | -0.73 % | 0.413 | +0.84 % | 0.000 | -1.28 % | edges_per_ms |
| (6, 1) | dead | +0.14 % | 0.868 | +0.54 % | 0.000 | +0.85 % | edges_per_ms |
| (6, 3) | dead | -0.54 % | 0.531 | -0.12 % | 0.107 | +0.10 % | — |
| (7, 0) | core | +1.33 % | 0.144 | +0.55 % | 0.000 | +1.09 % | edges_per_ms |
| (4, 0) | control | +1.78 % | 0.011 | +0.05 % | 0.545 | -0.00 % | var10k |
| (0, 7) | control | -1.31 % | 0.066 | -0.01 % | 0.885 | +0.09 % | — |

## C — the tap read digitally (edge counter, 100 ms windows): the node on pin 18, the output on 27

Original: pin 27 17,481 edges per ms (spread 0.25 %); pin 18 not driven.

| Node | Class | Node's edges per ms (pin 18) | Spread (CV) | Output's Δ edges (pin 27) | q | Effect |
|---|---|---|---|---|---|---|
| (5, 0) | dead | 17,518 | 0.18 % | +0.56 % | 0.000 | yes |
| (5, 1) | dead | 0 | 0.00 % | +0.05 % | 0.452 | — |
| (5, 2) | dead | 0 | 0.00 % | +0.36 % | 0.000 | yes |
| (5, 3) | dead | 0 | 0.00 % | +0.17 % | 0.009 | yes |
| (6, 0) | core | 17,570 | 0.28 % | +1.10 % | 0.000 | yes |
| (6, 1) | dead | 17,460 | 0.19 % | +0.64 % | 0.000 | yes |
| (6, 3) | dead | 0 | 0.00 % | +0.01 % | 0.759 | — |
| (7, 0) | core | 17,490 | 0.21 % | +0.75 % | 0.000 | yes |
| (4, 0) | control | 0 | 0.00 % | -0.03 % | 0.739 | — |
| (0, 7) | control | 0 | 0.00 % | +0.09 % | 0.047 | yes |
