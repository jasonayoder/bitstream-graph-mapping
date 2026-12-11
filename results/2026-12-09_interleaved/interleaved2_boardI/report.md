# Interleaved replication: interleaved2_boardI

Board 28D025075881B72E, 150 complete rounds, 10 conditions per round (original twice = null). Effect = geometric-mean ratio of the knockout to the mean of the two originals of the same round; p = paired sign-flip permutation test; null = orig_a vs orig_b (95 % CI of its mean).

## var10k

Null (orig_a vs orig_b, same bitstream): mean +0.26 % (95 % CI -0.4 … +1.0 %, p = 0.459); single-evaluation sd 4 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | -3.5 | -4.0 … -2.9 | 0.0000 | YES |
| node_5_6_c0 | -2.1 | -2.7 … -1.4 | 0.0000 | YES |
| pair_c0 | -4.9 | -5.5 … -4.2 | 0.0000 | YES |
| node_4_4_c1 | -3.2 | -3.8 … -2.5 | 0.0000 | YES |
| node_5_6_c1 | -1.8 | -2.4 … -1.1 | 0.0000 | YES |
| pair_c1 | -5.0 | -5.6 … -4.3 | 0.0000 | YES |
| node_6_6_c0 | -0.1 | -0.8 … +0.6 | 0.7951 | no |
| conn_7_4_B | -15.6 | -16.1 … -15.0 | 0.0000 | YES |

## edges_per_ms

Null (orig_a vs orig_b, same bitstream): mean -1.90 % (95 % CI -3.9 … +0.2 %, p = 0.077); single-evaluation sd 13 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | +24.6 | +22.8 … +26.6 | 0.0000 | YES |
| node_5_6_c0 | +16.7 | +14.9 … +18.7 | 0.0000 | YES |
| pair_c0 | +32.5 | +30.4 … +34.8 | 0.0000 | YES |
| node_4_4_c1 | +24.6 | +22.8 … +26.8 | 0.0000 | YES |
| node_5_6_c1 | +17.0 | +15.3 … +19.0 | 0.0000 | YES |
| pair_c1 | +32.8 | +30.7 … +35.1 | 0.0000 | YES |
| node_6_6_c0 | -1.7 | -3.9 … +0.4 | 0.1183 | no |
| conn_7_4_B | +50.5 | +48.1 … +53.3 | 0.0000 | YES |

## duty

Null (orig_a vs orig_b, same bitstream): mean -0.90 % (95 % CI -2.3 … +0.6 %, p = 0.220); single-evaluation sd 9 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | +7.2 | +6.1 … +8.5 | 0.0000 | YES |
| node_5_6_c0 | +7.2 | +6.1 … +8.6 | 0.0000 | YES |
| pair_c0 | +9.3 | +8.2 … +10.7 | 0.0000 | YES |
| node_4_4_c1 | +7.2 | +6.1 … +8.5 | 0.0000 | YES |
| node_5_6_c1 | +7.3 | +6.2 … +8.7 | 0.0000 | YES |
| pair_c1 | +9.4 | +8.3 … +10.8 | 0.0000 | YES |
| node_6_6_c0 | -1.0 | -2.5 … +0.5 | 0.2026 | no |
| conn_7_4_B | +14.7 | +13.4 … +16.1 | 0.0000 | YES |

Temperature vs var10k over 300 original evaluations: r = +0.11
Temperature vs edges_per_ms over 300 original evaluations: r = +0.31
Temperature vs duty over 300 original evaluations: r = +0.30
