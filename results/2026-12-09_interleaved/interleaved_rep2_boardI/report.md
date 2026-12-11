# Interleaved replication: interleaved_rep2_boardI

Board 28D025075881B72E, 150 complete rounds, 9 conditions per round (original twice = null). Effect = geometric-mean ratio of the knockout to the mean of the two originals of the same round; p = paired sign-flip permutation test; null = orig_a vs orig_b (95 % CI of its mean).

## var10k

Null (orig_a vs orig_b, same bitstream): mean -0.53 % (95 % CI -6.0 … +4.9 %, p = 0.853); single-evaluation sd 34 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | +10.9 | +7.3 … +15.1 | 0.0000 | YES |
| node_4_4_c1 | +10.2 | +6.5 … +14.4 | 0.0000 | YES |
| node_5_6_c0 | +11.5 | +7.9 … +15.7 | 0.0000 | YES |
| node_5_6_c1 | +11.7 | +8.3 … +16.0 | 0.0000 | YES |
| node_6_6_c0 | +0.1 | -4.6 … +4.7 | 0.9667 | no |
| node_6_6_c1 | -1.4 | -7.2 … +3.6 | 0.6525 | no |
| conn_7_4_B | -4.2 | -7.4 … -0.5 | 0.0168 | no |

## edges_per_ms

Null (orig_a vs orig_b, same bitstream): mean +0.76 % (95 % CI -7.6 … +9.5 %, p = 0.864); single-evaluation sd 53 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | +67.1 | +57.9 … +77.6 | 0.0000 | YES |
| node_4_4_c1 | +67.0 | +58.1 … +77.5 | 0.0000 | YES |
| node_5_6_c0 | +54.4 | +46.6 … +63.7 | 0.0000 | YES |
| node_5_6_c1 | +52.1 | +44.0 … +61.5 | 0.0000 | YES |
| node_6_6_c0 | +0.9 | -6.4 … +8.3 | 0.8056 | no |
| node_6_6_c1 | -1.7 | -9.6 … +6.1 | 0.6872 | no |
| conn_7_4_B | +118.8 | +106.1 … +133.5 | 0.0000 | YES |

## duty

Null (orig_a vs orig_b, same bitstream): mean +0.74 % (95 % CI -6.7 … +8.3 %, p = 0.848); single-evaluation sd 47 % (log).

| Condition | Effect % | 95 % CI % | p | CI outside the null CI and p < 0.01 |
|---|---|---|---|---|
| node_4_4_c0 | +37.1 | +30.6 … +44.7 | 0.0000 | YES |
| node_4_4_c1 | +36.7 | +30.2 … +44.2 | 0.0000 | YES |
| node_5_6_c0 | +37.0 | +30.7 … +44.3 | 0.0000 | YES |
| node_5_6_c1 | +35.6 | +29.4 … +42.8 | 0.0000 | YES |
| node_6_6_c0 | +1.0 | -5.6 … +7.5 | 0.7715 | no |
| node_6_6_c1 | -1.3 | -8.6 … +5.7 | 0.7278 | no |
| conn_7_4_B | +53.3 | +45.6 … +62.3 | 0.0000 | YES |

Temperature vs var10k over 300 original evaluations: r = +0.42
Temperature vs edges_per_ms over 300 original evaluations: r = +0.55
Temperature vs duty over 300 original evaluations: r = +0.53
