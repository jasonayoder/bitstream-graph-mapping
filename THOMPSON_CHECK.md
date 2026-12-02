# Thompson-cell template check (th10x10_inv1_e0)

template th10x10_inv1_e0: 100 tiles routed locally; input pin 26 -> LC6@(15,30) in_0 via 4 switches; output N-out LC1@(18,30) -> pin 27 via 2 switches
- contention: 0; stray span/routing switches outside the two IO routes: 0
- colbuf invariance (random genome, clocked): OK
- decompile == intended for 12 random genomes (6 clocked): OK; interlock S3+S4 passed on all

| test genome | clocked | pin sim == cell model | highs in model | toggles in model |
|---|---|---|---|---|
| wire | False | match | 80 | 32 |
| wire_inv | False | match | 77 | 32 |
| wire_reg | True | match | 80 | 31 |
| wire_clockless_regbit | False | match | 80 | 32 |
| const0 | False | match | 157 | 0 |
| const1 | False | match | 0 | 0 |

ALL OFFLINE CHECKS: PASS
