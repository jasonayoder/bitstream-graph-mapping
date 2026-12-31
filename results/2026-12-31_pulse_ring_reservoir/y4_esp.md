# Echo-state test, variant y4, board C: 300 pairs of sequences

The two inputs of a pair differ in their first 32 bits and are the same in the last 32. Time 0 = the first common bit reaches the node. Shares of signal values that differ, averaged over the pairs and the reservoir's captured signals.

| Reservoir (elements; buffer pairs) | Different past: before the inputs agree | 0–100 ns after | 100–300 ns | 300–600 ns | Same input (floor), 300–600 ns | Back at the floor after |
|---|---|---|---|---|---|---|
| 0: 17, 18; 4, 4 | 47.1% | 46.2% | 45.6% | 44.6% | 33.7% | 896 ns |
| 1: 17, 18; 9, 9 | 42.5% | 32.0% | 13.6% | 5.7% | 2.5% | 542 ns |
