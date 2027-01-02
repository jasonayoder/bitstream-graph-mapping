# Two more searches over reservoir wirings on the chip, and the first chip tests of the tools for what comes next (2027-01-01)

**Question.** The user (WORKLOG item 29): "Yes, do that set up future ideas and code for other future work as well,
go go go" — in answer to the proposal to start a second seed and a 48-node search on board C. The
[first search](../2026-12-31_reservoir_search/README.md) took random 24-node Boolean-network reservoirs from a
capacity of 1.6–7.3 to 19.6 of a possible 24, but it was one run. (1) Does a second run with other random networks
end in the same place? (2) Does the search still work with twice as many nodes? (3) Do the tools written for the
next steps — a repeat/transfer measurement, one configurable bitstream that can be many networks, a map of networks
instead of one winner, a task as the score — work on a chip, not only in simulation?

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; every health check passed (14 and
13 during the two searches, one after every later step). Searches: `pulse_decay/evolve_res.py`, run from a frozen
copy of the code (`snapshot_run.sh`, `start_item29.sh`) — 48 nodes, seed 1, 2026-12-31 23:08 to 2027-01-01 04:09
(5 hours); 24 nodes, seed 2, 04:10–07:10 (3 hours). Network, score (strict processing capacity: 700 fresh random
64-bit sequences, a linear readout of the present sample of all node outputs, r² summed over the parities of all
162 subsets of up to four of the last eight input bits; at most the number of nodes) and search (four parents,
children with one to three mutations, twelve random networks as start and baseline) exactly as in the first search.
Then, on 2027-01-01 from 07:31: the four final parents and two random start networks of each search rebuilt from
their descriptions and measured five more times with fresh sequences (`measure_res.py`); calibration of the
configurable bitstream (`xres.py chain`, `analyze_chain.py`); three 12-minute searches that exercise the new options
(`start_item29_checks.sh`).

## Result
![Strict processing capacity against the number of measurements for the 48-node search. Grey dots, every measurement; blue line, the best network so far. The twelve random start networks lie between 2.9 and 13.2. The best rises to 17 within 50 measurements, 25 at 200, 28.5 at 400 and 30.9 at the end of 826 measurements; the limit of 48 is drawn as a dashed line](nodes48.png)

![The same for the second 24-node search. The random start networks lie between 1.4 and 13.7; the best reaches 16 within 25 measurements, 18.8 at 100, 20.4 at 400 and 20.8 at the end of 748 measurements; the limit is 24](seed2.png)

| Search | Measurements | Twelve random networks (median) | Four final parents | Rebuilt, 5 more measurements each (all 20) | By order 1 / 2 / 3 / 4 | Windowed (6 samples) | Repeats differ |
|---|---|---|---|---|---|---|---|
| 24 nodes, seed 1 (first search, 2026-12-31) | 687 | 1.6–7.3 (4.2) | 19.4–19.6 | 19.26–19.71 | 6.1 / 7.5–7.9 / 4.2–4.4 / 1.4–1.5 | 42–43 | 0.4–0.5 % |
| **24 nodes, seed 2** | 748 | 1.4–13.7 (4.0) | **20.83** (all four) | 20.65–20.88 | 6.1–6.2 / 8.0–8.6 / 5.8–6.2 / 0.3–0.5 | 45.6–45.7 | 0.3–0.4 % |
| **48 nodes** | 826 | 2.9–13.2 (6.5) | **30.8–30.9** | 30.68–31.10 | 5.8–5.9 / 11.9–12.5 / 9.4–9.5 / 3.1–3.7 | 65–67 | 0.1–0.3 % |

- **The first result was not luck.** A second run from other random networks ends at 20.8 of 24, a little above
  the first (19.6); both are 82–87 % of what 24 signals can carry. The rebuilt networks repeat their scores to
  ±0.1 (20.65–20.88; the two random ones 4.6–4.9 and 13.6–13.8).
- **The two runs built the same kind of network.** As in the first run the winners have all eight allowed input
  nodes (start: four), more copy nodes (11.8 of 24 instead of 4.0 — delay lines), fewer nodes in feedback loops
  (11 instead of 17) and no XOR node at all. Seed 2 happened to draw one good random network (13.7, three times the
  median) and all its winners descend from it, in 16 steps.
- **It scales, with a different kind of network.** 48 nodes reach 30.9 — half as much again as 24 nodes, 64 % of
  the new limit of 48 — and were still rising when the five hours ended (+1.0 in the last hour). The gain is in
  processing, not in memory: order 1 stays at 5.8 (of 8), while the orders 2, 3 and 4 give 12.0, 9.5 and 3.6
  (24 nodes: 8.3, 6.0 and 0.4). And these winners look different: sixteen input nodes (the most allowed), FEWER
  copy nodes than the random start (4.0 instead of 6.7), and as many nodes in feedback loops as at the start
  (36 of 48) — the large network stays recurrent, where the small ones turned into delay lines with combinations.
  94 % of all mutated networks scored above the best random one; the best network descends from the best random
  one in 31 steps (28 changes of a source, 14 of an input, 9 of a function).
- **Speed:** 165 measurements per hour with 48 nodes, 250 with 24. The measurement sets the pace (48 nodes: about
  180 uploads of up to 16,000 stream cycles, 22 s), not the three build processes.

### The tools for the next steps, on the chip for the first time

![Share of the input's ones that each node of a 24-node copy chain still shows, for the two generations of the configurable bitstream. First generation (blue): 150 % at node 0, between 30 and 95 % up to node 9, 21 % at node 10, falling to 0 at node 22. Second generation (orange): 100 % at nodes 0 to 9 except one node at 149 %, between 107 and 143 % at nodes 10 to 15, 149 % from node 16 to the end](chain.png)

- **The repeat measurement** (`measure_res.py` on `boardpool.py`) worked on its first run on a chip: it gave the
  confirmation columns of the table above.
- **A fault in the board runner, found by the first calibration and fixed.** `xres.Board.trials` used one variable
  both for the configuration it sends with every stream and for the per-trial fields; after the first upload batch
  the configuration was lost. In the first chain calibration only 42 of 200 trials had been configured — the other
  158 ran the all-zero network. The same fault would have stopped any run with per-trial fields (the equalisation
  task) at its second batch. The overnight searches were not affected (their code copy was taken before the fault
  was written; they send neither). A test now runs the runner against a stand-in for the upload and fails on the
  old code.

**Calibration of the configurable bitstream** (one bitstream, 24 nodes; which network it is comes as 288
configuration bits with every stream). Three test networks, random input, on board C:

| Test network | First generation (`v1`) | Second generation (`v2`) |
|---|---|---|
| Every node passes the input on (only the registers that launch and capture) | 18 of 24 nodes exact copies; 4 show every pulse one sample longer, 1 a sample late | 23 of 24 exact |
| Pairs: one node passes the input on, the next copies it (one hop) | 9 of the 12 copies exact, one sample later (two for the hops that cross into another column) | 11 of 12 exact |
| One chain through all 24 nodes | no node an exact copy; half of the ones gone by node 8, 21 % left at node 10, none at node 22 | every node still carries the whole input; 8 nodes exact copies; from node 16 on every pulse one sample longer |
| Time of one hop | 24.0 ns (1.15 samples) | 23.5 ns (1.13 samples) |

Why the first generation loses the signal: a hop is eight lookup tables in a row that all pass a rising edge more
slowly than a falling one, so every pulse gets shorter
([the effect the pulse-decay work measures](../2026-12-22_pulse_decay/README.md)); and its function cell has a short
gap at its output whenever the second input falls while the first is 1. In the timing simulation, where both edges
are equally fast, the same chain loses nothing. The second generation (written, built, checked and put on the chip
this morning) makes **every stage invert**, so an edge travels alternately as a rising and as a falling one, and
computes the function **side by side** instead of in a row. Its pulses grow slightly instead (about 1 ns per hop,
against a loss of several ns per hop before). The five nodes of `v1` that are not exact with the input fed in
directly are among the seven with the longest path to their capture register (nextpnr's numbers): their edges
arrive just when the register looks.

**The same 16 networks on both bitstreams** (`vrc_v1_v2.md`): twelve random networks have the same capacity on
average (5.45 on `v1`, 5.21 on `v2`; single networks differ by up to 5 either way); four networks evolved on `v1`
keep 9.4 of their 11.4 on `v2`. So carrying a signal further does not by itself make a random network a better
reservoir; whether a search can use it is being tested (two 2-hour searches from the same start, WORKLOG item 30).

**Three 12-minute searches with the new options** (tests of the tools; about 50 measurements each, all health
checks passed):

| Option | Measurements | Start (random networks) | After 12 minutes | What it showed |
|---|---|---|---|---|
| `--vrc v1`: candidates are configurations of the one bitstream, no toolchain | 60 | 0.9–8.9 (median 5.1) | 11.4 | runs at 5 measurements per minute; random configurations are as good as random built networks |
| `--qd`: a map of networks (memory × nonlinear processing) instead of four parents | 47 | 1.7–7.2 | 18 cells filled, best total 9.5 | the map and its picture come out (`check_qd_map.png`) |
| `--task equal`: channel equalisation at 24 dB as the score, 24 nodes | 64 | error rate 0.59–0.74 | 0.31 | runs (no stop at the second batch); for scale: input bits alone 0.004, linear equaliser 0.003, software bound 0.0015. 11 of 75 candidates were refused by the build (shell below 52.8 MHz with both placement seeds) — a cost of the four input channels; at 48 nodes nine of nine random networks built |

**Conclusion.** Search over wirings, judged on the chip, is repeatable (two seeds: 19.6 and 20.8 of 24) and
scales (30.9 with 48 nodes, still rising) — and the large network is a different, recurrent kind of reservoir, not
a bigger copy of the small ones. The tools for the next steps work on a chip, after one real fault was found and
fixed; and the configurable bitstream is now in a second generation that carries signals through all its nodes.
**Limits:** one board (C) throughout — transfer to other boards is the first thing to test when they are free
(2027-01-02); each search is one run; the 48-node search was stopped by the clock, not by a plateau; the three
12-minute searches are tool tests, not results; the comparison of the two bitstreams on capacity is 16 networks
measured once each; whether `v2` is the better substrate for a search is open. Running now (WORKLOG item 30): a
6-hour search for a channel equaliser, then a 2-hour search on each configurable bitstream. Journal
[44](../../docs/history/44_RESERVOIR_SEARCH_2.md).

**Later (added 2027-01-01 evening, nothing above changed):** the runs announced here are done — the equaliser
search in [`2027-01-01_equaliser_search`](../2027-01-01_equaliser_search/README.md) (error rate 3.4 %; plain delay
lines would give 0.42 %), the two configurable bitstreams compared by a search each in
[`2027-01-01_configurable_bitstream_search`](../2027-01-01_configurable_bitstream_search/README.md) (18.4 of 24 on
`v1`, 16.7 on `v2`).

## Files
| File | What |
|---|---|
| `nodes48.png`, `nodes48.md` | the 48-node search: progress, final parents, line of descent, composition, repeat measurements (`analyze_evolve.py`) |
| `seed2.png`, `seed2.md` | the same for the second 24-node search |
| `nodes48_log.jsonl`, `seed2_log.jsonl` | every measurement: network, parent, mutations, capacity by order (strict and windowed), repeatability |
| `nodes48_genomes.json.gz`, `seed2_genomes.json.gz` | every network as a `design5` variant: unpack and build with `PULSE_VARIANTS=<file>` |
| `nodes48_confirm.jsonl`, `seed2_confirm.jsonl` | the repeat measurements of rebuilt networks (`measure_res.py`) |
| `chain.png`, `chain_v1_*.md`, `chain_v2_*.md` | calibration of the two configurable bitstreams: per node, after how many samples a rising and a falling step of the input show, how exactly, and how much of the input is left — patterns `inputs`, `pairs`, `chain` (`xres.py chain`, `analyze_chain.py`) |
| `vrc_v1_v2.md`, `vrc_v1_v2.jsonl` | sixteen networks measured as configurations of both bitstreams (`measure_res.py --also-vrc v2`) |
| `check_vrc.md`, `.png`; `check_qd.md`, `.png`, `check_qd_map.png`; `check_equal.md`, `.png` | the three 12-minute searches with the new options (`start_item29_checks.sh`) |
