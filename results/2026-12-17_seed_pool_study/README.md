# Seed pools against pure random sampling for the slow-oscillator map, all nine boards (2026-12-17)

**Question.** The user asked (WORKLOG item 19, verbatim): "What if we seed a bunch of random loops and mutstions of
then as a comparison point for the purely random circuits? Maybe try different seeds which are repeatedly mutated to
for like an hour?" Does starting MAP-Elites from a pool of designed or earlier circuits, then mutating what enters
the map, fill the 56 × 8 slow-oscillator map faster than pure random sampling — and does it find slow, steady
oscillators that random sampling does not?

**Setup.** Seven arms chosen by the user from ten ideas, each run for 1 hour on all nine boards (one archive per
board), one arm after another on the night of 2026-12-17 (00:01–07:10). Every setting matches the random baseline
of 2026-12-16 ([results/2026-12-16_slow_osc_random_baseline](../2026-12-16_slow_osc_random_baseline/README.md)):
mode `twoin` 8×8, input-free, clockless; oscillation task (edge counts on pin 27, 5 × 200 ms windows); objective
steadiness × slowness; map = frequency (56 bins, 1 kHz–40 MHz) × loop-tangle size (8 bins); no re-measurement. The
only differences: the run starts from a seed pool (`seed_genomes`) and then mutates the map's entries
(`random_init: 0`). Pools (`configs/seed_pools/`, built by `tools/studies/seed_pools.py`):

| Arm | Seed pool |
|---|---|
| `loops` | 200 random loops of 2–64 nodes (one inverting node), every other node constant 0 |
| `loops_bg` | the same kind of loops written into otherwise random genomes |
| `coupled` | 200 circuits of 2–3 random loops sharing one XOR node |
| `biased` | 200 random genomes with a random walk of nodes that read the node before them |
| `elites` | 105 earlier elites: the best circuit per frequency / loop-tangle cell of the pilot and the random baseline |
| `rings` | the 10 hand-built rings of 1–64 nodes and mutants of them |
| `slow` | the random baseline's 54 live circuits below 1 MHz and mutants of them |

Configs `configs/hw_slow_osc_seed_<arm>.yaml`; launcher `runs/seed_study/run_all.sh`; ~2,950 circuits per board and
arm (as in the baseline); all 63 runs ended normally and every board passed its health check after every arm
(`progress.log`). Analysis: `tools/analysis/seed_study.py`.

## Result
![Left: occupied share of the 448 map cells against circuits generated, mean of nine boards, one line per arm. The random baseline (dashed) ends at 7.6 percent; elites rises fastest to 20.6, coupled 17.0, loops_bg 16.2, biased 14.4, loops 14.1 (a late jump after 2,300 circuits), slow 13.2, rings 10.4. Right: final coverage of each board per arm as dots with the median as a bar: random 4.5 to 11.8 percent; the seeded arms spread widely, single boards reaching 32 to 38 percent while others stay near 5](coverage.png)

| Arm | Mean coverage | Range (9 boards) | Boards above the baseline on the same board | After the pool alone | Boards reaching < 1 MHz / < 100 kHz | Map rows reached |
|---|---|---|---|---|---|---|
| random (baseline) | 7.6 % | 4.5–11.8 % | — | — | 6 / 3 | 1–4 |
| `elites` | **20.6 %** | 6.9–28.3 % | **9 of 9** | 7.4 % | 8 / 5 | 1–5 |
| `coupled` | 17.0 % | 9.2–27.5 % | **9 of 9** | 6.1 % | 6 / 6 | 1–7 |
| `loops_bg` | 16.2 % | 5.1–34.8 % | **9 of 9** | 4.1 % | 5 / 3 | 1–7 |
| `biased` | 14.4 % | 8.5–24.8 % | **9 of 9** | 3.5 % | 3 / 0 | 1–7 |
| `loops` | 14.1 % | 4.2–35.9 % | 6 of 9 | 4.3 % | 4 / 3 | 1–7 |
| `slow` | 13.2 % | 5.8–32.1 % | 8 of 9 | 4.2 % | 7 / 3 | 1–5 |
| `rings` | 10.4 % | 3.8–38.4 % | 2 of 9 | 2.6 % | 2 / 2 | 1–7 |

Map rows: 1 = a 1-node loop, 2 = 2 nodes, 3 = 3–4, 4 = 5–8, 5 = 9–16, 6 = 17–32, 7 = 33–64 nodes. Per-board table
and the steady-circuit table: [`report.md`](report.md).

- **Seeding beats pure random sampling.** Four arms beat the baseline on every one of the nine boards (by chance
  alone that happens with probability 1 in 512 per arm). `elites` fills 2.7× as much of the map as random sampling,
  `coupled` 2.2×. `rings` is the exception: from only 10 distinct circuits it beat the baseline on just 2 boards.
- **Mutation does most of the work.** The pools alone fill 2.6–7.4 %; the rest is added by mutating the map's
  entries during the hour, and the curves are still rising at the end.
- **Only seeded loops reach the long-loop rows.** Rows 5–7 (loops of 9–64 nodes), which random circuits never
  reach, are filled by every arm seeded with designed loops; `elites` and `slow`, which come from earlier random
  circuits, stay in rows 1–5 like the baseline.
- **Each board is close to all-or-nothing.** On some boards a family of descendants suddenly spreads over almost the
  whole frequency axis (e.g. `rings` on board G after ~1,400 circuits, 38.4 %; `loops` on board E after ~2,000,
  35.9 %) while the same arm on another board stays above ~3 MHz all hour (`rings` on A 6.7 %, `loops` on G 4.2 %).
  Hence the wide ranges: one hour on one board is partly a lottery.
- **More steady cells, and slower steady candidates.** Seeded arms hold up to twice as many cells with a steady
  circuit (spread below 3 %): `biased` 57.8, `coupled` 54.9, `elites` 52.1 per board against 28.4 for random. The
  slowest steady-looking circuits: **10.2–17.7 kHz on board I** (`elites`, 8 circuits, spreads 1.2–3.0 %, loops of
  3–4 nodes) and 94–200 kHz on boards C and D (several arms); random sampling's slowest steady circuit was 674 kHz.
  All 93 steady circuits below 300 kHz are listed in [`slow_steady.csv`](slow_steady.csv).

**Conclusion.** Seeding helps clearly: with the same budget, starting from earlier elites or from coupled random loops
fills two to three times as much of the map as random sampling, and designed loops are the only way into the
long-loop rows. Earlier elites carry the most information, but they are not a fair comparison on budget (they come
from two earlier hours of search). What this does not show: the steady slow circuits are single measurements
without re-measurement — the 10–18 kHz circuits on board I must be re-measured before they count (the oscillation
MAP-Elites of journal 26 found slow elites that did not reproduce when re-measured). Each arm ran once per board, at a different time of night, and the
baseline a day earlier; the all-or-nothing behaviour means a ranking between neighbouring arms (e.g. `loops_bg`,
`biased`, `loops`) is not reliable from one hour. Next steps (the user decides): re-measure the slow steady
candidates; repeat the best arms (and random) with re-measurement on, or for longer, to separate the strategies from
luck; combine an elite pool with coupled loops. Full story:
[journal 34 — the seed-pool study](../../docs/history/34_SEED_POOL_STUDY.md). **Later the same day:** all 93 slow
steady-looking circuits re-measured 10× on their boards — none is steady (0 of 93; median spread 12.8 %), so the
steady-cell counts and slowest steady circuits above reflect lucky single measurements
([results/2026-12-17_slow_candidates_remeasured](../2026-12-17_slow_candidates_remeasured/README.md)).

## Files
| File | What |
|---|---|
| `coverage.png` | the figure: coverage against circuits generated (mean of nine boards) and final coverage per board |
| `report.md` | coverage per arm and per board, coverage after the pool, rows reached, steady cells, slowest steady circuits |
| `slow_steady.csv` | every steady circuit (spread < 3 %) below 300 kHz: arm, board, evaluation number, frequency, spread, row |
| `progress.log` | the overnight launcher's log: start and end of each arm, exit codes, health checks |
