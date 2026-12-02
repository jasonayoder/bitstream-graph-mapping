# Full-fabric test: 5280 nodes (maximum density: every node asks for 4 inputs)

- Nodes: 5280 (every LC of all 660 logic tiles); registered: 2723
- Spine edges: 5277 (3 serpentine chains, one per RAM-separated island; starts at nodes [0, 1200, 4080])
- Extra edges tried / kept: 17451 / 15843
- Total edges: 21120; edges between tiles: 14635; self-loops: 135
- Inputs per node: {4: 5280}  (mean 4.00)
- Graph built in 751s
- Compiled in 795s

## Collision checks

- stray bits: 0; span/routing switches on: 0  (795s)
- multi-driver nets: 0  (798s)
- colbuf: 131 missing drivers before fix; 131 bits set by the fix; check after fix exit 0; only ColBufCtrl bits: True
- .bin size 104086 bytes  (799s)
- decompiled: 5280 nodes, 21120 edges  (804s)
- simulation: 82 samples, 0 mismatching nodes, 5280 nodes toggled, 0 not emitted by icebox_vlog  (831s)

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

Local tracks used per tile (of 32): min 18, max 30, mean 24.9
LC inputs used per tile (of 32): min 32, max 32, mean 32.0
Total time 832s
