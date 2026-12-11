# Digital-task fabric template check (8x8, input tile (0,0) at (17, 30), output (10, 23))

crossings: 0 fixed span paths, 0 switches
template twoin8x8_lc0_e0: 64 nodes, 16 combos each routable; input pin 26 -> LC7@(17,30) in_0 (2 sw); output LC0@(10,23) -> pin 27 (4 sw)
- contention 0; stray switches 0
- colbuf invariance: OK
- tracer + interlock, 4 random genomes: OK

| genome | tracer/interlock | pin sim == Step model (bits) | balanced accuracy (delay 8) | ones in output |
|---|---|---|---|---|
| copy_comb | OK | match (255) | 0.5447 | 143 |
| delay8 | OK | match (255) | 1.0000 | 137 |
| delay3 | OK | match (255) | 0.5094 | 140 |
| const0 | OK | match (255) | 0.5000 | 0 |
| const1 | OK | match (255) | 0.5000 | 256 |
| dagWS_reg0 | OK | match (255) | 0.5691 | 60 |
| dagWS_reg1 | OK | match (255) | 0.5000 | 256 |
| dagWS_reg2 | OK | match (255) | 0.5940 | 193 |

ALL OFFLINE CHECKS: PASS
