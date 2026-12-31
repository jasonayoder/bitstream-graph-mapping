# Processing capacity by order (parities of subsets of the last 8 input bits)

Linear readout of the last 6 samples of all captured signals, tested on unseen sequences. Per order: capacity = sum of r² over the subsets (maximum: the number of subsets), and how many subsets are read out with at least 90 % correct.

| Variant | Signals | Order 1 (8 single bits) | Order 2 (28 pairs) | Order 3 (56 triples) | Order 4 (70 quadruples) | Total (of 162) |
|---|---|---|---|---|---|---|
| y12 (y12_stream) | 24 | 7.4 (8 of 8) | 4.3 (2 of 28) | 0.3 (0 of 56) | 0.0 (0 of 70) | 12.0 |
| n4 (n4_stream) | 37 | 2.7 (0 of 8) | 3.9 (0 of 28) | 3.3 (0 of 56) | 1.4 (0 of 70) | 11.3 |
| n6 (n6_stream) | 31 | 8.0 (8 of 8) | 8.2 (7 of 28) | 8.4 (6 of 56) | 1.9 (1 of 70) | 26.5 |
| n7 (n7_stream) | 31 | 8.0 (8 of 8) | 10.5 (10 of 28) | 7.5 (5 of 56) | 0.9 (0 of 70) | 26.9 |
| n8 (n8_stream) | 36 | 8.0 (8 of 8) | 16.9 (16 of 28) | 15.9 (9 of 56) | 7.7 (6 of 70) | 48.6 |
| n9 (n9_stream) | 35 | 8.0 (8 of 8) | 20.1 (20 of 28) | 30.1 (30 of 56) | 4.0 (4 of 70) | 62.2 |
