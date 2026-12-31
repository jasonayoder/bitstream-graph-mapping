# Processing capacity by order (parities of subsets of the last 8 input bits)

Linear readout of all captured signals, tested on unseen sequences. Per order: capacity = sum of r² over the subsets (maximum: the number of subsets; in brackets how many subsets are read out with at least 90 % correct). Strict = the present sample only; windowed = the last 6 samples.

## Strict readout (present sample)

| Variant | Signals | Order 1 (of 8) | Order 2 (of 28) | Order 3 (of 56) | Order 4 (of 70) | Total (of 162) |
|---|---|---|---|---|---|---|
| y12 (y12_stream) | 24 | 5.6 (3) | 1.4 (0) | 0.2 (0) | 0.0 (0) | 7.2 |
| n4 (n4_stream) | 37 | 0.8 (0) | 1.1 (0) | 1.1 (0) | 0.5 (0) | 3.5 |
| n6 (n6_stream) | 31 | 7.1 (6) | 4.6 (3) | 3.5 (2) | 0.7 (0) | 15.8 |
| n8 (n8_stream) | 36 | 8.0 (8) | 5.2 (4) | 6.6 (3) | 3.2 (2) | 23.0 |
| n9 (n9_stream) | 35 | 8.0 (8) | 5.3 (5) | 10.1 (10) | 1.0 (1) | 24.4 |
| b3 (b3_stream) | 24 | 4.5 (4) | 0.5 (0) | 0.0 (0) | 0.0 (0) | 5.0 |
| b5 (b5_stream) | 24 | 4.0 (3) | 1.5 (1) | 0.2 (0) | 0.0 (0) | 5.7 |
| s14b (s14b_stream) | 24 | 5.3 (5) | 4.0 (2) | 1.0 (0) | 0.1 (0) | 10.4 |

## Windowed readout (6 samples)

| Variant | Signals | Order 1 (of 8) | Order 2 (of 28) | Order 3 (of 56) | Order 4 (of 70) | Total (of 162) |
|---|---|---|---|---|---|---|
| y12 (y12_stream) | 24 | 7.4 (8) | 4.3 (2) | 0.3 (0) | 0.0 (0) | 12.0 |
| n4 (n4_stream) | 37 | 2.7 (0) | 3.9 (0) | 3.3 (0) | 1.4 (0) | 11.3 |
| n6 (n6_stream) | 31 | 8.0 (8) | 8.2 (7) | 8.4 (6) | 1.9 (1) | 26.5 |
| n8 (n8_stream) | 36 | 8.0 (8) | 16.9 (16) | 15.9 (9) | 7.7 (6) | 48.6 |
| n9 (n9_stream) | 35 | 8.0 (8) | 20.1 (20) | 30.1 (30) | 4.0 (4) | 62.2 |
| b3 (b3_stream) | 24 | 8.0 (8) | 3.0 (3) | 0.0 (0) | 0.0 (0) | 11.0 |
| b5 (b5_stream) | 24 | 7.7 (8) | 9.6 (6) | 1.0 (0) | 0.0 (0) | 18.3 |
| s14b (s14b_stream) | 24 | 8.0 (8) | 12.7 (9) | 4.4 (4) | 0.4 (0) | 25.5 |

