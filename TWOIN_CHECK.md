# Two-input full-fabric template check (twoin22x30_lc0_e0)

crossings: 120 fixed span paths, 240 switches
template twoin22x30_lc0_e0: 660 nodes, 16 combos each routable; input pin 26 -> LC7@(15,30) in_0 (4 sw); output LC0@(18,30) -> pin 27 (2 sw)
- contention: 0; stray span/routing switches outside crossings + IO routes: 0
- colbuf invariance (random genome, clocked): OK
- serpentines use 114/120 crossings (both phases together); unused: [((5, 30), (7, 30)), ((7, 1), (5, 1)), ((7, 29), (5, 29)), ((18, 30), (20, 30)), ((20, 1), (18, 1)), ((20, 29), (18, 29))]
- tracer: every node input driven by its intended source, 6 random genomes (3 clocked): OK; interlock S3+S4 + size OK on all
- tracer, genome that reads every crossing (all 120 span paths): OK

| test genome | clocked | tracer | interlock | pin sim == node model | highs | toggles |
|---|---|---|---|---|---|---|
| dag_WN_x1 | False | OK | OK | match | 60 | 24 |
| dag_WN_x2 | False | OK | OK | match | 60 | 24 |
| dag_WN_xreg | True | OK | OK | match | 57 | 23 |
| dag_WS | False | OK | OK | match | 0 | 0 |
| dag_EN | False | OK | OK | match | 0 | 0 |
| dag_WS_reg | True | OK | OK | match | 117 | 0 |
| dag_EN_reg | True | OK | OK | match | 117 | 0 |
| serp0 | False | OK | OK | match | 60 | 24 |
| serp1 | False | OK | OK | match | 60 | 24 |
| serp0_inv | False | OK | OK | match | 57 | 24 |

ALL OFFLINE CHECKS: PASS
