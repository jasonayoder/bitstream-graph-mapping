# 36 The 4-day QD study of the slow-oscillator map (2026-12-19 to 12-22)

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

## Day 3 (2026-12-21; 35 board runs, all ended normally, health checks all passed)
gate_loops start (pool seed 5 and the run seed the same for all arms), 5 h each: 3 flips with crossover (the setting
of days 1–2) 57.7 % (54–60 % over boards), 8 flips 54.2 %, 1 flip 50.1 % (one board at 30 %), 3 flips without
crossover 48.3 % (one board at 36 %); control 9.5 %. The reference recipe gave 60.4 / 56.0 / 57.7 % on three days: a
day-to-day spread of about 4 points, so only "no crossover" and "1 flip" are clearly worse. Keep 3 flips with
crossover. [`results/2026-12-22_qd4_day3/`](../../results/2026-12-22_qd4_day3/README.md).

## Day 4 (2026-12-22; all runs ended normally, health checks all passed)
`tools/studies/qd4_elites.py`: the 2,013 final elites of day 2's 10-hour gate_loops maps, 10× on their own board and
3× on a neighbouring board (A → B → … → I → A).
- Own board: confirmed (steady in ≥ 8 of 10 repeats, frequency within one bin) 30 % overall — 96 % above 4 MHz, 48 %
  at 1–4 MHz, 7 % at 100 kHz–1 MHz, 0 of 883 below 100 kHz. 87 confirmed cells per board = 19 % of the map, against
  the 64 % held.
- Other board: 12 % confirmed (50 % above 4 MHz, ~0 below); nearly all slower elites run steadily at about 10 or
  30 MHz there: the slow behaviour belongs to the board, not to the circuit as wired.
- Reference run (recipe, pool seed 6, 12 h): 57.5 % at 5 h, 65.5 % at 10 h, 67.8 % at 12 h (62–72 %); control 10.0 %.

## Conclusion
Recipe: MAP-Elites from 1,000 gate_loops circuits, 3 flips, crossover 0.3, 20 % re-measurement — reproducible
(60.4 / 56.0 / 57.7 / 57.5 % after 5 h on four days) and twice a random start. But a finished map's real content is
its fast third; the slow cells hold erratic, board-specific circuits, and re-measurement during the run does not keep
them out. Final report: [`results/2026-12-23_qd4_final/`](../../results/2026-12-23_qd4_final/README.md).
