# graph_asc self-test

Neighbour directions from the chipdb: {'bnl': (-1, -1), 'bnr': (1, -1), 'bot': (0, -1), 'lft': (-1, 0), 'rgt': (1, 0), 'tnl': (-1, 1), 'tnr': (1, 1), 'top': (0, 1)}
Tracks per LC-output signal (own tile): 4; per neighbour signal: [2]

## Determinism
- icepack run twice on the same .asc gives identical .bin: True

## Random graphs: compile -> pack -> unpack -> decompile -> simulate

| graph | nodes | edges | DFFs | tiles used | place/route retries | bits set | decompiled graph == compiled | .bin deterministic | sim mismatches | toggling nodes |
|---|---|---|---|---|---|---|---|---|---|---|
| g0 | 6 | 12 | 4 | 3 | 0 | 121 | True | True | 0 | 5 |
| g1 | 10 | 26 | 6 | 6 | 0 | 226 | True | True | 0 | 4 |
| g2 | 16 | 34 | 9 | 11 | 0 | 355 | True | True | 0 | 11 |
| g3 | 24 | 58 | 13 | 16 | 0 | 534 | True | True | 0 | 18 |
| g4 | 32 | 78 | 19 | 21 | 0 | 670 | True | True | 0 | 17 |
| g5 | 40 | 97 | 21 | 20 | 0 | 808 | True | True | 0 | 19 |
| g6 | 48 | 119 | 30 | 31 | 0 | 1032 | True | True | 0 | 30 |
| g7 | 64 | 133 | 33 | 43 | 0 | 1260 | True | True | 0 | 31 |
| g8 | 80 | 190 | 38 | 34 | 0 | 1710 | True | True | 0 | 37 |
| g9 | 96 | 254 | 52 | 39 | 4 | 2214 | True | True | 0 | 75 |

All checks passed for 10/10 graphs. Simulation compared every node output, every half-cycle, between a reference Verilog model of the graph and the netlist icebox_vlog extracts from the unpacked bitstream.

## Graph-level mutations -> bit-level diffs

| mutation | bits changed | decompile check | sim mismatches |
|---|---|---|---|
| change function of one node | 8 bits in 1 tile(s) [(11, 14)] | ok | 0 |
| toggle register on one node | 1 bits in 1 tile(s) [(11, 14)] | ok | 0 |
| add node (input from existing node) | 25 bits in 1 tile(s) [(10, 13)] | ok | 0 |
| rewire one edge | 5 bits in 1 tile(s) [(11, 14)] | ok | 0 |
| remove leaf node | 25 bits in 1 tile(s) [(10, 15)] | ok | 0 |
