# 36 The 4-day QD study of the slow-oscillator map (2026-12-19 →, in progress)

WORKLOG item 19. The user's request (verbatim): "Id like to try running more qd variance maximization runs over this
weekend and next week. Help.me.sketch a plan to use them for the next 4 days that will help capture useful.data on
what is most effective"; answers: "Slow osc map, not var max", keep the objective (steadiness × slowness), keep one
board free ("Free G"). Interim results: [`results/2026-12-21_qd4_days1-2/`](../../results/2026-12-21_qd4_days1-2/README.md).

## Plan
Seven boards (A–F, I), every arm on all of them, one archive per board; MAP-Elites with 20 % re-measured elites; each
day ends with a 1-hour random-sampling control (drift). Day 1: which start (random, gate_loops, loop_readout, mixed),
5 h each. Day 2: the best two, 10 h each, new seeds, reversed order. Day 3: search settings on the best start (1, 3,
8 bit-flips; no crossover), 5 h each. Day 4: re-measure the elites 10×, check them on other boards, a reference run.
Configs `configs/qd4/`, launcher `runs/qd4/run_day.sh`, analysis `tools/analysis/qd4_study.py` (coverage = cells the
archive holds after re-measurement; measurements = new circuits + re-measured elites).

## Days 1–2 (2026-12-19/20; 56 board runs, all ended normally, health checks all passed)
- After 5 h (~14,850 measurements per board): gate_loops 60.4 %, mixed 58.3 %, loop_readout 50.8 %, random start
  30.7 %; control 8.1 %.
- Day 2, new seeds: gate_loops 56.0 % at the day-1 budget and 64.2 % after 10 h (57–72 % over boards, still +9 cells
  per 2,000 measurements); mixed 42.2 % / 54.0 % (one weak board); control 9.0 %.
- About half of the re-measured elites moved to another cell (frequency changed by more than a bin), a few were
  dropped: the map's cells are not all stable; day 4 measures how many are.
- Conclusion so far: start from gate_loops; longer runs keep paying slowly.

## Day 3 (2026-12-21, running)
gate_loops start (pool seed 5, the same for all arms), 1 / 3 / 8 bit-flips and 3 without crossover, 5 h each.
