# Pure random sampling of slow-oscillator circuits on all nine boards: how much of the map it fills (2026-12-16)

**Question.** The user asked (WORKLOG item 19, verbatim): "lets start with a baseline of just purely random circuits,
lets do that across all boards seeing what kind of percentage we get with 1 hr of running. I'd like a graph of the
percentage of occupied locations in the grid over number of generated circuits". This is the baseline (S0) of a
fixed-budget study of how best to populate a MAP-Elites map of slow, steady oscillators: every other strategy has
to beat it.

**Setup.** All nine boards (A–I), one archive per board, all at the same time for 1 hour (2026-12-16, from
16:28). Mode `twoin` 8×8, no input, clockless; oscillation task (edge counts on pin
27, 5 × 200 ms windows); objective steadiness × slowness = 1 / (1 + spread / 3 %) × (1 kHz / f)^0.1. Map of 56 × 8 =
448 cells: frequency (0.05-decade bins from 1 to 10 kHz, then 0.1-decade bins up to 40 MHz) × loop-tangle size (the
largest feedback loop in the output's cone: 0, 1, 2, 3–4, 5–8, 9–16, 17–32, 33–64 nodes). MAP-Elites with every
circuit a fresh random genome (`random_init` larger than the budget) and no re-measurement, so the occupancy is
exactly what random sampling finds. Config: [`config.yaml`](config.yaml) (`configs/hw_slow_osc_random_baseline.yaml`);
analog firmware v5 with patch uploads. Health checks passed on all nine boards.

## Result
![Occupied cells in percent of 448 against circuits generated, one line per board: all rise quickly in the first 300 circuits to 2 to 4 percent, then slowly; after about 2,950 circuits board C reaches 11.8 percent, D 10.7, B 9.6, A 7.6, F 6.9, G 6.7, E and I 5.4, H 4.5; the title notes that a random circuit can reach at most 50 percent of the grid](coverage.png)

| Board | Circuits | Occupied cells | % of grid |
|---|---|---|---|
| A | 2,944 | 34 | 7.6 % |
| B | 2,944 | 43 | 9.6 % |
| C | 2,976 | 53 | 11.8 % |
| D | 2,944 | 48 | 10.7 % |
| E | 2,944 | 24 | 5.4 % |
| F | 2,976 | 31 | 6.9 % |
| G | 2,944 | 30 | 6.7 % |
| H | 2,944 | 20 | 4.5 % |
| I | 2,944 | 24 | 5.4 % |

- **After an hour random sampling fills 4.5–11.8 % of the grid**, and the curves are still rising slowly (about one
  new cell per 100–300 circuits at the end).
- **Half the grid is out of reach for random circuits:** computed on the PC for random genomes, the output's loop is
  never larger than 16 nodes and 9–16 only in 0.08 % of them, so three of the eight loop rows stay empty whatever the
  budget (the title's 50 %).
- **Only 11.3 % of random circuits oscillate at all** (3,004 of 26,560).
- **Slow means erratic.** Three circuits came out below 100 kHz — 1.5 kHz (board D), 4.1 kHz (F), 12.7 kHz (E) — with
  window-to-window spreads of 7,164 %, 67 % and 372 %. Of the 51 between 100 kHz and 1 MHz, 37 are on board C, and
  only one is steadier than 3 % (674 kHz on C, 2.4 %).
- **Features of the live circuits** ([`features_report.md`](features_report.md), [`features.png`](features.png)): a
  larger loop tangle goes weakly with slower circuits (rank correlation −0.19).

**Conclusion.** Random sampling alone covers about a tenth of the map in an hour, mostly at the fast end, and does not
produce steady slow oscillators. The hand-built rings measured right after
([results/2026-12-16_ring_oscillators](../2026-12-16_ring_oscillators/README.md)) explain why: even a ring through all
64 nodes runs at 4.3 MHz, so steady sub-MHz cells may simply be empty in this fabric. The coverage curve is still the
yardstick for the other initialization strategies, but which cells are reachable at all needs to be settled first.
Full story: [journal 33 — the slow-oscillator search](../../docs/history/33_SLOW_OSCILLATOR_SEARCH.md).
Later (2026-12-17): seven seed pools against this baseline, same settings — up to 2.7× the coverage
([results/2026-12-17_seed_pool_study](../2026-12-17_seed_pool_study/README.md)).

## Files
| File | What |
|---|---|
| `config.yaml` | the run's configuration (one archive per board; the user's request in `notes`) |
| `coverage.png` | the figure: occupied cells against circuits generated, per board (`tools/analysis/qd_coverage.py`) |
| `coverage.md` | the table above |
| `features_report.md` | genome features against frequency for all 3,004 live circuits (`tools/analysis/slow_osc_features.py`) |
| `features.png` | frequency against loop-tangle size and against self-reading nodes |
