# Echo-state test, variant y9, board C: 300 pairs of sequences

The two inputs of a pair differ in their first 32 bits and are the same in the last 32. Time 0 = the first common bit reaches the node. Shares of signal values that differ, averaged over the pairs and the reservoir's captured signals.

| Reservoir (elements; buffer pairs) | Different past: before the inputs agree | 0–100 ns after | 100–300 ns | 300–600 ns | Same input (floor), 300–600 ns | Back at the floor after |
|---|---|---|---|---|---|---|
| 0: 12, 13; 6, 6 | 44.0% | 32.5% | 18.1% | 10.9% | 5.9% | 708 ns |
| 1: 24, 25; 12, 12 | 43.5% | 33.1% | 14.7% | 6.3% | 1.8% | 646 ns |
