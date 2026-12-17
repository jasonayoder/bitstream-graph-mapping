# 34 Seed pools for the slow-oscillator map: seven arms against pure random sampling (2026-12-17)

WORKLOG item 19, continued from [journal 33](33_SLOW_OSCILLATOR_SEARCH.md). The user's question (verbatim): "What if we
seed a bunch of random loops and mutstions of then as a comparison point for the purely random circuits? Maybe try
different seeds which are repeatedly mutated to for like an hour?" Results, figure and tables:
[`results/2026-12-17_seed_pool_study/`](../../results/2026-12-17_seed_pool_study/README.md).

## Method
Ten seed ideas were offered; the user chose seven arms ("Recommended 7"): `loops` (random loops of 2–64 nodes, one
inverting node, rest constant 0), `loops_bg` (the same in random genomes), `coupled` (2–3 loops sharing an XOR
node), `biased` (random genomes with a random walk of copying nodes), `elites` (the best circuit per cell of the
pilot and the random baseline, 105), `rings` (the 10 hand-built rings + mutants), `slow` (the baseline's 54
sub-MHz circuits + mutants). New tool `tools/studies/seed_pools.py` (pools in `configs/seed_pools/`, ~200 genomes
each); seven configs identical to the random baseline except `seed_genomes` and `random_init: 0` (the pool first,
then mutants of the map's entries). A 2-minute smoke test of `loops` on board A: 96 of 96 seeds alive, rows 5–7
reached at once. Overnight 00:01–07:10, 1 hour per arm on all nine boards, one arm after another; every run ended
normally, all 63 health checks passed. Analysis: new tool `tools/analysis/seed_study.py` (a first pass mixed the
`loops` and `loops_bg` folders through a too-wide file pattern; the tool matches folder names exactly).

## Findings
- **Coverage after an hour (mean of nine boards):** random 7.6 %; `elites` 20.6 %, `coupled` 17.0 %, `loops_bg`
  16.2 %, `biased` 14.4 %, `loops` 14.1 %, `slow` 13.2 %, `rings` 10.4 %. `elites`, `coupled`, `loops_bg` and
  `biased` beat the baseline on all nine boards, `slow` on 8, `loops` on 6, `rings` on 2.
- **Mutation does most of it:** the pools alone fill 2.6–7.4 %; the curves still rise after an hour.
- **Long loops only from designed seeds:** every arm seeded with designed loops fills rows 5–7 (loops of 9–64
  nodes); `elites`, `slow` and random stay in rows 1–5.
- **All-or-nothing per board:** some boards break through — a family of descendants spreads over almost the whole
  frequency axis down to ~1 kHz after 1,400–2,000 circuits (`rings` on G 38.4 %, `loops` on E 35.9 %) — while the
  same arm elsewhere stays above ~3 MHz (`rings` on A 6.7 %, `loops` on G 4.2 %).
- **Steady cells** (spread < 3 %) per board: random 28.4; `biased` 57.8, `coupled` 54.9, `elites` 52.1. Slowest
  steady-looking circuits (single measurements): 10.2–17.7 kHz on board I (`elites`, 8 circuits, loops of 3–4
  nodes), 94–200 kHz on boards C and D; random sampling's slowest was 674 kHz.

## What it means
Seeding fills the map two to three times faster than random sampling, and designed loops are the only route into the
long-loop rows. The `elites` arm benefits from two earlier hours of search, so it is not budget-fair. The slow steady
circuits are candidates until re-measured. One run per arm and board, at different times of night, plus the
all-or-nothing behaviour, make close rankings unreliable. Open (the user decides): re-measure the slow candidates;
repeat the best arms and random with re-measurement or for longer; combine elites with coupled loops.
