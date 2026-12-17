# configs/seed_pools — starting genomes for the map-initialization study

Seed pools for the slow-oscillator MAP-Elites arms (WORKLOG item 19; configs `../hw_slow_osc_seed_<pool>.yaml`).
Each file is `{"about": <what it holds>, "genomes": [hex, …]}`, read through a config's `seed_genomes`: the run
measures every genome of the pool first, then mutates whatever entered the map. Built on the PC by
`tools/studies/seed_pools.py configs/seed_pools` (seed 1), which documents each pool in detail.

| File | What |
|---|---|
| `pool_loops.json` | 200 random loops of 2–64 nodes (one inverting node), every other node constant 0 |
| `pool_loops_bg.json` | 200 random loops written into otherwise random genomes |
| `pool_coupled.json` | 200 circuits of 2–3 random loops sharing one XOR node |
| `pool_biased.json` | 200 random genomes with a random walk of nodes reading the node before them |
| `pool_elites.json` | 105 earlier elites: the best circuit per frequency / loop-tangle cell of the pilot and random baseline |
| `pool_rings.json` | the 10 hand-built rings of 1–64 nodes and mutants of them (200) |
| `pool_slow.json` | the random baseline's 54 live circuits below 1 MHz and mutants of them (200) |
