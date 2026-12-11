# Interleaved replication: interleaved2_0DD7

Board 0DD72323B12CBB01, 150 complete rounds, 10 conditions per round (original twice = null). Effect = geometric-mean ratio of the knockout to the mean of the two originals of the same round; p = paired sign-flip permutation test; null = orig_a vs orig_b (95 % CI of its mean).

## edges_per_ms

Null (orig_a vs orig_b, same bitstream): mean +0.16 % (95 % CI -0.1 … +0.4 %, p = 0.155); single-evaluation sd 1 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | -0.3 | -0.4 … -0.1 | 0.0037 | YES |
| node_5_6_c0 | -2.6 | -2.8 … -2.4 | 0.0000 | YES |
| pair_c0 | -2.9 | -3.1 … -2.7 | 0.0000 | YES |
| node_4_4_c1 | -0.3 | -0.5 … -0.1 | 0.0056 | YES |
| node_5_6_c1 | -2.5 | -2.6 … -2.3 | 0.0000 | YES |
| pair_c1 | -2.9 | -3.1 … -2.7 | 0.0000 | YES |
| node_6_6_c0 | +0.1 | -0.1 … +0.3 | 0.3387 | no |
| conn_7_4_B | -31.1 | -31.3 … -30.9 | 0.0000 | YES |

## duty

Null (orig_a vs orig_b, same bitstream): mean +0.01 % (95 % CI -0.0 … +0.0 %, p = 0.170); single-evaluation sd 0 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | +0.7 | +0.6 … +0.7 | 0.0000 | YES |
| node_5_6_c0 | -0.0 | -0.1 … -0.0 | 0.0006 | YES |
| pair_c0 | +0.6 | +0.6 … +0.6 | 0.0000 | YES |
| node_4_4_c1 | +0.7 | +0.6 … +0.7 | 0.0000 | YES |
| node_5_6_c1 | -0.0 | -0.1 … -0.0 | 0.0000 | YES |
| pair_c1 | +0.6 | +0.6 … +0.6 | 0.0000 | YES |
| node_6_6_c0 | -0.1 | -0.1 … -0.1 | 0.0000 | YES |
| conn_7_4_B | -0.8 | -0.8 … -0.8 | 0.0000 | YES |

Temperature vs edges_per_ms over 300 original evaluations: r = -0.33
Temperature vs duty over 300 original evaluations: r = -0.36
