# Ten generators of starting circuits against pure random genomes, all nine boards (2026-12-18)

**Question.** The user asked (WORKLOG item 19, verbatim): "Lets do another batch of trying to randomize the start
population more fully NO ongoing running algorithm though, lets just focus on methods of generating the initial
seeds without using existing ones", and "try to let things run longer so each method can show if it is stalling and
what that slope looks like". Which way of generating circuits from scratch, with no search algorithm and no earlier
circuits, fills the 56 × 8 slow-oscillator map best — and where does each one stall?

**Setup.** Eleven arms, each 1.2 hours on all nine boards (one archive per board), one after another on the night of
2026-12-17/18 (18:47–08:14): ten generators and a pure-random control. Each generator arm measures only the genomes of
its own pool, in a fixed order (4,800 per pool, more than an arm measures; a smoke test confirmed that the measured
genomes are exactly the pool's, so nothing is mutated). Pools: `tools/studies/seed_pools.py --set generators --n 4800
--seed 2` (not in git; they rebuild exactly). Everything else matches the random baseline of 2026-12-16: mode `twoin`
8×8, input-free, clockless; oscillation task (edge counts on pin 27, 5 × 200 ms windows); map = frequency (56 bins,
1 kHz–40 MHz) × loop-tangle size (8 rows). Configs `configs/seedgen/`; all 99 runs ended normally and every board
passed its health check after every arm (`progress.log`); board H was removed from the lab only afterwards.
Analysis: `tools/analysis/seedgen_study.py`.

| Arm | Generator (every genome built from scratch) |
|---|---|
| `random` | pure random genomes (the control) |
| `gate_loops` | a random loop of 2–64 nodes whose nodes apply random 2-input functions (depending on the predecessor) to the predecessor and a random second input, in a random genome |
| `loop_readout` | a random copy-and-invert loop plus a random path of 1–12 processing nodes from it; output at the path's end |
| `biased` | a random genome plus a random walk of nodes that copy the node before them |
| `coupled` | 2–3 random loops sharing one XOR node, rest constant 0 |
| `copy_heavy` | random genomes whose nodes mostly (80 %) copy or invert one input |
| `self_loops` | random genomes with 1–8 nodes reading their own output |
| `stratified` | one copy-and-invert loop per genome, sizes spread equally over the map's seven loop rows, rest constant 0 |
| `sparse` | random genomes with only 5–100 % of the nodes active |
| `loops` | one random copy-and-invert loop of 2–64 nodes, rest constant 0 |
| `loops_bg` | the same loop in an otherwise random genome |

## Result
![Left: occupied share of the 448 map cells against circuits generated, mean of nine boards. gate_loops and loop_readout rise fastest, to 17.8 and 16.7 percent at about 3,550 circuits; biased 12.8, coupled 11.1, copy_heavy 9.9, self_loops 9.1; the random control (bold) 8.2; stratified 7.5 and sparse 7.3 flatten early; loops and loops_bg stop near 5.0 percent after a few hundred circuits. Right: the rate of new cells per 1,000 circuits: the best generators start at 15 to 19 and fall to about 1 to 2.5 by 1,500 to 2,000 circuits, like random; loops, loops_bg and stratified fall to nearly 0](coverage.png)

| Arm | At 1,000 circuits | At 2,900 | At the end (~3,550) | Range over 9 boards | Boards above the control (same board) | End slope (new cells per 1,000) | Live circuits | Rows reached |
|---|---|---|---|---|---|---|---|---|
| **`gate_loops`** | **13.1 %** | **16.8 %** | **17.8 %** | 11.6–31.0 % | 9 of 9 | 1.39 % | 19 % | 2–7 |
| **`loop_readout`** | 12.5 % | 15.8 % | 16.7 % | 12.9–28.3 % | 9 of 9 | **1.64 %** | 28 % | 2–7 |
| `biased` | 9.5 % | 12.4 % | 12.8 % | 8.3–22.3 % | 9 of 9 | 0.99 % | 17 % | 1–6 |
| `coupled` | 8.7 % | 10.6 % | 11.1 % | 9.6–17.0 % | 9 of 9 | 0.79 % | 56 % | 4–7 |
| `copy_heavy` | 6.8 % | 9.5 % | 9.9 % | 6.2–16.3 % | 9 of 9 | 0.35 % | 14 % | 1–4 |
| `self_loops` | 6.5 % | 8.6 % | 9.1 % | 5.1–15.6 % | 8 of 9 | 0.94 % | 33 % | 1–4 |
| random (control) | 5.2 % | 7.3 % | 8.2 % | 4.9–13.2 % | — | 0.89 % | 11 % | 1–4 |
| `stratified` | 6.8 % | 7.4 % | 7.5 % | 4.5–11.4 % | 1 of 9 | 0.10 % | 99 % | 1–7 |
| `sparse` | 4.9 % | 6.8 % | 7.3 % | 4.0–12.9 % | 1 of 9 | 0.40 % | 9 % | 1–3 |
| `loops` | 4.6 % | 4.9 % | 5.0 % | 3.8–7.6 % | 0 of 9 | 0.15 % | 100 % | 2–7 |
| `loops_bg` | 4.7 % | 5.0 % | 5.0 % | 3.8–8.0 % | 0 of 9 | 0.00 % | 100 % | 2–7 |

Rows: 1 = a 1-node loop, 2 = 2 nodes, 3 = 3–4, 4 = 5–8, 5 = 9–16, 6 = 17–32, 7 = 33–64 nodes. Per-board table:
[`report.md`](report.md).

- **No drift between nights.** Tonight's random control covers 7.3 % at 2,900 circuits, exactly as the random
  baseline of 2026-12-16 did (and 11 % of its circuits are alive both times), so the arms compare directly with it.
- **A loop with varied logic wins.** `gate_loops` (2.2× random at the end, 2.5× at 1,000 circuits) and
  `loop_readout` (2.0×, and the steepest end slope) both guarantee a feedback loop and then vary what the circuit
  does with it. They beat the control on every board and reach the long-loop rows 5–7, which random genomes never do.
- **Guaranteed oscillation alone stalls.** Clean copy-and-invert loops (`loops`, `loops_bg`, `stratified`) almost all
  oscillate (99–100 %) but give a narrow set of frequencies: `loops` and `loops_bg` stop finding new cells after a few
  hundred circuits (5.0 %, end slope ≈ 0) and `stratified` flattens at 7.5 %, below random. A random background
  around the loop (`loops_bg`) changes nothing: the background is not connected to the output.
- **Where they stall.** Every generator finds new cells fastest at the start; the good ones fall from 15–19 to about
  1–2.5 new cells per 1,000 circuits by 1,500–2,000 circuits and then add cells at roughly the random control's rate,
  without stopping within 1.2 hours. Only the clean-loop generators reach a slope near zero.
- **No lottery without mutation.** Each arm keeps the same order of boards (C highest, H and E lowest) and narrow
  spreads, unlike the mutation runs of the seed-pool study, where single boards jumped from 5 % to 35 %.
- **Compared with the seed-pool study** (with mutation, 1 hour): `gate_loops` alone at 2,900 circuits (16.8 %) beats
  every seeded arm there except `elites` (20.6 %, built from two earlier hours of search), and `coupled` loops with
  mutation (17.0 %); plain loops gain almost everything from mutation (5.0 % here, 14.1 % there).

**Conclusion.** Without any search, the best way to start a slow-oscillator map in this fabric is to generate a
feedback loop and let random logic act on and around it (`gate_loops`, `loop_readout`): twice the coverage of random
genomes, on every board, including the long-loop rows. Loops alone are not enough — they need variety in their logic,
whether generated (here) or by mutation (the seed-pool study). Limits: one pool and one run per generator; coverage
counts any live circuit, not steady ones (single measurements of slow circuits are unreliable,
[re-measurement](../2026-12-17_slow_candidates_remeasured/README.md)); board H took part and has since left the lab.
Natural next step (the user decides): start MAP-Elites from a `gate_loops` or `loop_readout` pool, with elites
re-measured during the run, on the eight remaining boards. Full story:
[journal 35 — seed generators](../../docs/history/35_SEED_GENERATORS.md).

## Files
| File | What |
|---|---|
| `coverage.png` | the figure: coverage against circuits generated, and the rate of new cells |
| `report.md` | the table above with coverage at 1,000 / 2,900 / end, boards reaching < 1 MHz and < 100 kHz, and per board |
| `order.txt` | the arms in the order they ran |
| `progress.log` | the overnight launcher's log: start and end of each arm, exit codes, health checks |
