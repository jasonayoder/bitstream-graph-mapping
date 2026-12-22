# configs/qd4 — the 4-day QD study of the slow-oscillator map (WORKLOG item 19)

What makes MAP-Elites on the slow-oscillator map most effective (coverage per board-hour, confirmed steady cells,
consistency across boards)? One folder per day, each with the arms in `order.txt`, run one after another on boards
A–F and I (board G is kept free for GLaDOS tests) by `runs/qd4/run_day.sh <day>` (not in git: a loop over
`bgm run configs/qd4/<day>/<arm>.yaml`). All arms use the map and objective of `../hw_slow_osc_random_baseline.yaml`;
the search arms re-measure 20 % of each batch from the archive. Starting pools are not in git: rebuild them with
`python tools/studies/seed_pools.py runs/qd4/pools --set generators --n 1000 --seed 3`; `pool_mixed.json` is the
first 500 genomes of `pool_gate_loops.json` and of `pool_coupled.json`, interleaved.

| Folder | What |
|---|---|
| `day4/` | the reference run: the winning recipe (gate_loops start, 3 flips, crossover) for 12 h with new seeds (pool seed 6 → `runs/qd4/pools_s6`), then the control; before it `tools/studies/qd4_elites.py` re-measures day 2's elites (`runs/qd4/run_day4.sh`) |
| `day3/` | which search settings help? the gate_loops start (pool seed 5 → `runs/qd4/pools_s5`, run seed 20261221) with 8, 3 (no crossover), 1 and 3 expected bit-flips, 5 h each, then the control |
| `day2/` | how long until it plateaus, and is it luck? the two best day-1 starts (mixed, gate_loops) for 10 h each with new seeds (run 20261220, pools seed 4 → `runs/qd4/pools_s4`), then the 1-hour control |
| `day1/` | does the best start still win once the search runs? random, gate_loops, loop_readout and mixed starts (1,000 circuits each, then mutation), 5 h each, plus a 1-hour random-sampling control |
