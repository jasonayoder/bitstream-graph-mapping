# Full-fabric test: 5280 nodes

- Nodes: 5280 (every LC of all 660 logic tiles); registered: 2723
- Spine edges: 5277 (3 serpentine chains, one per RAM-separated island; starts at nodes [0, 1200, 4080])
- Extra edges tried / kept: 8098 / 7879
- Total edges: 13156; edges between tiles: 7665; self-loops: 78
- Inputs per node: {1: 1371, 2: 1290, 3: 1271, 4: 1348}  (mean 2.49)
- Graph built in 156s
- Compiled in 173s

## Collision checks

- stray bits: 0; span/routing switches on: 0  (174s)
- multi-driver nets: 0  (176s)
- colbuf: 131 missing drivers before fix; 131 bits set by the fix; check after fix exit 0; only ColBufCtrl bits: True
- .bin size 104086 bytes  (178s)
- decompiled: 5280 nodes, 13156 edges  (181s)
- simulation: 82 samples, 0 mismatching nodes, 3872 nodes toggled, 0 not emitted by icebox_vlog  (197s)

| check | result |
|---|---|
| 1. every LC used exactly once | PASS |
| 2. no set bit outside the graph subsets | PASS |
| 3. no span-wire buffer or routing switch on | PASS |
| 4. no wire with two drivers (net level, whole fabric) | PASS |
| 5. column buffers repaired, repair touched only ColBufCtrl bits | PASS |
| 6. icepack deterministic and .bin -> .asc identical | PASS |
| 7. decompiled graph == compiled graph | PASS |
| 8. simulation: every node output matches the reference model | PASS |

Local tracks used per tile (of 32): min 9, max 27, mean 17.5
LC inputs used per tile (of 32): min 11, max 28, mean 19.9
Total time 198s
