# Echo-state test, variant y12, board C: 400 pairs of sequences

The two inputs of a pair differ in their first 32 bits and are the same in the last 32. Time 0 = the first common bit reaches the node. Shares of signal values that differ, averaged over the pairs and the reservoir's captured signals.

| Reservoir (elements; buffer pairs) | Different past: before the inputs agree | 0–100 ns after | 100–300 ns | 300–600 ns | Same input (floor), 300–600 ns | Back at the floor after |
|---|---|---|---|---|---|---|
| 0: 17, 18; 9, 9 | 45.0% | 35.0% | 22.0% | 14.7% | 7.1% | 792 ns |
| 1: 48, 49; 24, 24 | 41.5% | 32.5% | 19.6% | 10.8% | 1.6% | 833 ns |
