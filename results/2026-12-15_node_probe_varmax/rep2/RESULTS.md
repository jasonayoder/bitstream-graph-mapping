# Node probe of `results/2026-12-08_hw_varmax_rep2` (WORKLOG item 18)

Output node (5, 4); cone 8 nodes; controls [(4, 4), (1, 0)]; tap pin 18.

## A — the signal at each node (output moved there; ADC1 and edges on pin 27)

| Node | Class | ADC variance (var10k) | ADC mean (mV) | Edges per ms | Duty | Edge rate spread over repeats (CV) |
|---|---|---|---|---|---|---|
| (5, 4) (evolved output) | core | 1851 ± 144 | 1554 | 6,923 | 0.470 | 20.19 % |
| (4, 5) | core | 280 ± 7 | 1912 | 33,034 | 0.581 | 0.54 % |
| (5, 3) | core | 0 ± 0 | 3300 | 0 | 1.000 | 0.00 % |
| (5, 5) | core | 1421 ± 188 | 2446 | 2,713 | 0.752 | 20.68 % |
| (6, 4) | core | 1 ± 0 | 4 | 0 | 0.000 | 0.00 % |
| (6, 5) | core | 271 ± 11 | 1763 | 31,355 | 0.532 | 0.34 % |
| (7, 4) | core | 250 ± 6 | 1966 | 31,497 | 0.596 | 0.32 % |
| (7, 5) | core | 248 ± 7 | 1924 | 31,251 | 0.582 | 0.32 % |
| (4, 4) | control | 1908 ± 136 | 1932 | 1,992 | 0.598 | 14.05 % |
| (1, 0) | control | 0 ± 0 | 3300 | 0 | 1.000 | 0.00 % |

## B — what an extra wire from the node to pin 18 does to the evolved output (pin 27)

Change against the interleaved original; an effect needs q < 0.05 and a change larger than every sham (largest sham: var10k 3.32 %, edges 9.90 %).

| Node | Class | Δ ADC variance | q | Δ edges per ms | q | Δ duty | Effect |
|---|---|---|---|---|---|---|---|
| (4, 5) | core | +7.36 % | 0.032 | +32.87 % | 0.000 | +24.85 % | var10k, edges_per_ms |
| (5, 3) | core | -9.41 % | 0.223 | -14.51 % | 0.167 | -13.46 % | — |
| (5, 4) | core | +2.25 % | 0.453 | +2.28 % | 0.731 | +2.76 % | — |
| (5, 5) | core | -15.01 % | 0.002 | -26.38 % | 0.002 | -24.73 % | var10k, edges_per_ms |
| (6, 4) | core | -2.61 % | 0.199 | -12.20 % | 0.001 | -9.76 % | edges_per_ms |
| (6, 5) | core | +0.92 % | 0.771 | -0.68 % | 0.912 | +2.78 % | — |
| (7, 4) | core | -1.17 % | 0.493 | -8.69 % | 0.058 | -8.19 % | — |
| (7, 5) | core | +6.11 % | 0.080 | +16.90 % | 0.010 | +13.23 % | edges_per_ms |
| (4, 4) | control | +8.33 % | 0.448 | +9.26 % | 0.475 | +9.10 % | — |
| (1, 0) | control | +3.03 % | 0.378 | +9.74 % | 0.163 | +7.96 % | — |

## C — the tap read digitally (edge counter, 100 ms windows): the node on pin 18, the output on 27

Original: pin 27 5,278 edges per ms (spread 26.71 %); pin 18 not driven.

| Node | Class | Node's edges per ms (pin 18) | Spread (CV) | Output's Δ edges (pin 27) | q | Effect |
|---|---|---|---|---|---|---|
| (4, 5) | core | 0 | 0.00 % | +37.04 % | 0.001 | yes |
| (5, 3) | core | 0 | 0.00 % | +11.19 % | 0.005 | yes |
| (5, 4) | core | 7,035 | 7.82 % | +2.25 % | 0.572 | — |
| (5, 5) | core | 1,725 | 14.18 % | -8.26 % | 0.015 | yes |
| (6, 4) | core | 0 | 0.00 % | -5.48 % | 0.346 | — |
| (6, 5) | core | 31,730 | 0.28 % | -2.44 % | 0.548 | — |
| (7, 4) | core | 6,760 | 24.91 % | -11.82 % | 0.001 | yes |
| (7, 5) | core | 0 | 0.00 % | -5.01 % | 0.346 | — |
| (4, 4) | control | 1,269 | 32.80 % | -14.55 % | 0.015 | yes |
| (1, 0) | control | 0 | 0.00 % | +3.26 % | 0.346 | — |
