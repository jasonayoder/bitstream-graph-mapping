# Interleaved replication: interleaved2_B6E5

Board B6E59229BFBEB098, 150 complete rounds, 10 conditions per round (original twice = null). Effect = geometric-mean ratio of the knockout to the mean of the two originals of the same round; p = paired sign-flip permutation test; null = orig_a vs orig_b (95 % CI of its mean).

## edges_per_ms

Null (orig_a vs orig_b, same bitstream): mean -1.46 % (95 % CI -3.5 … +0.6 %, p = 0.167); single-evaluation sd 13 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | -36.5 | -40.8 … -32.5 | 0.0000 | YES |
| node_5_6_c0 | -35.8 | -39.2 … -32.3 | 0.0000 | YES |
| pair_c0 | -80.1 | -82.8 … -77.2 | 0.0000 | YES |
| node_4_4_c1 | -37.6 | -42.0 … -33.2 | 0.0000 | YES |
| node_5_6_c1 | -35.1 | -39.2 … -31.2 | 0.0000 | YES |
| pair_c1 | -81.1 | -83.6 … -78.4 | 0.0000 | YES |
| node_6_6_c0 | -1.0 | -2.7 … +0.7 | 0.2529 | no |
| conn_7_4_B | -70.6 | -71.0 … -70.2 | 0.0000 | YES |

## duty

Null (orig_a vs orig_b, same bitstream): mean -1.76 % (95 % CI -4.4 … +0.9 %, p = 0.198); single-evaluation sd 17 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | -15.0 | -24.9 … -3.0 | 0.0109 | no |
| node_5_6_c0 | -23.2 | -31.4 … -13.5 | 0.0001 | YES |
| pair_c0 | -47.3 | -59.4 … -30.9 | 0.0000 | YES |
| node_4_4_c1 | -8.1 | -20.1 … +6.1 | 0.2447 | no |
| node_5_6_c1 | -15.5 | -25.7 … -3.6 | 0.0138 | no |
| pair_c1 | -44.6 | -58.1 … -27.6 | 0.0000 | YES |
| node_6_6_c0 | -0.4 | -3.2 … +2.8 | 0.8118 | no |
| conn_7_4_B | +141.3 | +137.3 … +145.5 | 0.0000 | YES |

Temperature vs edges_per_ms over 300 original evaluations: r = -0.38
Temperature vs duty over 300 original evaluations: r = -0.39
