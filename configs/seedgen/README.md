# configs/seedgen — the seed-generation study (study 2 of the map initialization, WORKLOG item 19)

Can a generator of starting circuits, with no search algorithm and no earlier circuits, fill the slow-oscillator map
better than pure random genomes? Each config measures only the genomes of one generated pool (4,800 genomes, more
than the run can measure in its 1.2 hours, so nothing is mutated; if a pool ran out, random genomes would follow),
on every board still in the lab (`all`), one archive per board, otherwise identical to
`../hw_slow_osc_random_baseline.yaml`. The pools are not in git (9 MB); rebuild them exactly with
`python tools/studies/seed_pools.py runs/seedgen/pools --set generators --n 4800 --seed 2` (the generators are
described there). Run all arms in `order.txt` one after another with `runs/seedgen/run_all.sh` (not in git: a loop
over `bgm run configs/seedgen/<arm>.yaml`).

Results: [`results/2026-12-18_seed_generators`](../../results/2026-12-18_seed_generators/README.md) (journal 35).

| File | What |
|---|---|
| `order.txt` | the arms in the order they run (the random control in the middle of the night) |
| `loops.yaml` | one random loop of 2–64 nodes per genome, everything else constant 0 |
| `loops_bg.yaml` | the same loops in otherwise random genomes |
| `coupled.yaml` | 2–3 random loops sharing one XOR node |
| `biased.yaml` | random genomes with a random walk of nodes copying the node before them |
| `stratified.yaml` | loops spread equally over the map's seven loop-size rows (1 to 34–64 nodes) |
| `random.yaml` | pure random genomes: tonight's control (drift since the baseline of 2026-12-16) |
| `gate_loops.yaml` | random loops of random 2-input functions in random genomes |
| `sparse.yaml` | random genomes with only 5–100 % of the nodes active |
| `copy_heavy.yaml` | random genomes whose nodes mostly copy or invert one input |
| `self_loops.yaml` | random genomes with 1–8 nodes reading their own output |
| `loop_readout.yaml` | a loop plus a random processing path to the output, off the loop |
