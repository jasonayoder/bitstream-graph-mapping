# 35 Seed generators: starting circuits from scratch, no search, against random genomes (2026-12-18)

WORKLOG item 19, after [journal 34](34_SEED_POOL_STUDY.md). The user's request (verbatim): "Lets do another batch of
trying to randomize the start population more fully NO ongoing running algorithm though, lets just focus on methods
of generating the initial seeds without using existing ones", run longer "so each method can show if it is stalling
and what that slope looks like". Results: [`results/2026-12-18_seed_generators/`](../../results/2026-12-18_seed_generators/README.md).

## Method
Ten generators added to `tools/studies/seed_pools.py` (`--set generators`, one random stream per pool, 4,800 genomes
each; the study-1 pools still rebuild byte for byte): `loops`, `loops_bg`, `coupled`, `biased` (as in study 1),
`stratified`, `gate_loops`, `sparse`, `copy_heavy`, `self_loops`, `loop_readout`; the output pin never sits on the
input node (0, 0), which the pin gene cannot select. Eleven configs (`configs/seedgen/`): each generator arm measures
only its pool (`random_init` huge, so a pool that ran out would continue with random genomes, never mutation) and a
pure-random control in the middle of the night; 1.2 hours per arm on all nine boards. Smoke test (board A, 2 min):
the 96 measured genomes equal the pool's first 96. Night of 2026-12-17/18, 18:47–08:14, all 99 runs ended normally,
health 9/9 after every arm. Board H left the lab afterwards (2026-12-18). Analysis: new tool
`tools/analysis/seedgen_study.py` (coverage curves and the rate of new cells over a 500-circuit window).

## Findings
- Random control 7.3 % at 2,900 circuits = the baseline of 2026-12-16: no drift between nights.
- End coverage (mean of nine boards, ~3,550 circuits): `gate_loops` 17.8 %, `loop_readout` 16.7 %, `biased` 12.8,
  `coupled` 11.1, `copy_heavy` 9.9, `self_loops` 9.1, random 8.2, `stratified` 7.5, `sparse` 7.3, `loops` 5.0,
  `loops_bg` 5.0. The first five beat the control on all nine boards.
- Clean copy-and-invert loops oscillate almost always (99–100 %) but stall: `loops` and `loops_bg` after a few
  hundred circuits, `stratified` at 7.5 %. A loop whose nodes do varied logic (`gate_loops`) or feed a random
  processing path (`loop_readout`) covers twice what random genomes do and reaches the long-loop rows 5–7.
- Stall shape: the good generators fall from 15–19 to ~1–2.5 new cells per 1,000 circuits by 1,500–2,000 circuits and
  then keep pace with random; only the clean-loop generators reach ~0.
- Without mutation the boards keep the same order in every arm (C highest, H and E lowest): no lottery.

## What it means
Variety on top of a guaranteed loop is what fills the map: in study 1 mutation supplied it, here the generator does.
`gate_loops` alone (16.8 % at 2,900 circuits) beats every study-1 arm except `elites` (20.6 %) and mutated
`coupled` loops (17.0 %). Next (the user decides): MAP-Elites started from a `gate_loops` / `loop_readout` pool with
elites re-measured during the run, on the eight remaining boards.
