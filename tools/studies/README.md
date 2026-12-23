# tools/studies — experiments on evolved circuits beyond a plain run

A `bgm run` evolves circuits; these scripts ask questions *about* the circuits it found: which parts matter
(knockouts), whether a small effect is real (interleaved replication), whether a circuit behaves the same on other
boards, whether an archive's measurements reproduce. Most use hardware (ask first; one board via iCEFARM, health check
at the end, `tools/host/hw_guard.sh` checks during long runs); all are resumable or write results as they go.
Background: journals 23–26 in `docs/history/`.

### `ring_oscillators.py` — hand-built rings of 1 … 64 nodes on every board
- **What it does:** builds ring oscillators of 1, 2, 4, 8, 12, 16, 24, 32, 48 and 64 nodes on the 8×8 fabric (one
  inverting node, the rest copying; checked in the model and by the safety checks), measures each 10× on every board
  in parallel — one process per board, since iCEFARM clients hang when they share a process (edge counts, 5 × 200 ms
  windows) — and plots frequency and steadiness against loop length (WORKLOG item 19). Result:
  [results/2026-12-16_ring_oscillators](../../results/2026-12-16_ring_oscillators/README.md).
- **Run:** `python tools/studies/ring_oscillators.py build runs/rings` · `measure runs/rings --boards A,…,I` · `report runs/rings`
  (`measure-one … --circuits <file>` measures any `{"circuits": [{name, genome}]}` file; `divider_chain.py` uses it)
- **Use it when:** you want to know how slow and how steady a loop of a given length runs on a board.
- **You get:** `rings.json`, `measurements_<board>.jsonl`, `RESULTS.md`, `rings.png`.

### `divider_chain.py` — hand-built frequency dividers behind a ring, on every board
- **What it does:** places an 8-node ring and two toggle stages (master–slave flip-flops of 2-input nodes, clockless)
  on the 8×8 fabric by a search that respects the flip-flop's race rules, checks the decoded genome in an
  event-driven timing simulation, measures the ring and each stage's output on every board (with
  `ring_oscillators.py`'s measurement) and reports frequency, steadiness and division ratio (WORKLOG item 19).
  Result: [results/2026-12-16_divider_chain](../../results/2026-12-16_divider_chain/README.md).
- **Run:** `python tools/studies/divider_chain.py design runs/dividers/x` · `simulate runs/dividers/x` · `measure runs/dividers/x` · `report runs/dividers/x`
- **Use it when:** you want slow, steady signals from a fast ring, or a test of whether latches built from
  feedback loops work on a board.
- **You get:** `circuits.json`, `layout.txt`, `simulation.txt`, `measurements_<board>.jsonl`, `RESULTS.md`, `dividers.png`.

### `divider_fabric.py` — rings and divider chains on the full 22 × 30 fabric
- **What it does:** finds a divider-stage tile that chains by translation (4 × 6 nodes, the race rules of
  `divider_chain.py`), builds the hand-built existence proof (an 8-node ring and 12 halvings, checked in the timing
  simulation), measures its taps on every board, and writes the starting pools of the full-fabric evolution arms
  (`configs/fullfab/`: gate_loops circuits; rings with 1–3 divider tiles) (WORKLOG item 22).
- **Run:** `python tools/studies/divider_fabric.py tile` · `chain runs/fullfab/proof` · `measure runs/fullfab/proof` · `report runs/fullfab/proof` · `pools runs/fullfab/pools`
- **Use it when:** slow, steady signals are needed on the full fabric, by hand or as seeds for evolution.
- **You get:** `divider_tile.json` (the tile, next to the tool), `circuits.json`, `simulation.txt`, `measurements_<board>.jsonl`, `RESULTS.md`, `pool_*.json`.

### `qd4_elites.py` — are a finished map's elites real, and do they carry over to another board?
- **What it does:** takes the final archives of one arm of the 4-day QD study, measures every elite 10× on the board
  that found it and 3× on a neighbouring board, and reports per board and frequency band how many are alive, steady,
  still in their frequency bin, and confirmed (WORKLOG item 19, day 4).
- **Run:** `python tools/studies/qd4_elites.py build runs/qd4/day4` · `measure runs/qd4/day4` · `report runs/qd4/day4`
- **Use it when:** a quality-diversity map is finished and its coverage is to be trusted.
- **You get:** `own/` and `cross/` (candidates and measurements per board), `report.md`, `elites.csv`, `elites.png`.

### `remeasure_candidates.py` — are slow steady-looking circuits really steady?
- **What it does:** takes a list of candidates (arm, board, evaluation number; e.g. `seed_study.py`'s
  `slow_steady.csv`), looks up their genomes, measures each k times on its own board with a known ring as a control,
  and confirms a candidate only if at least 8 of 10 repeats are steady and its frequency holds (WORKLOG item 19).
- **Run:** `python tools/studies/remeasure_candidates.py build runs/x <candidates.csv>` · `measure runs/x` · `report runs/x`
- **Use it when:** a search reports a rare elite measured only once.
- **You get:** `candidates_<board>.json`, `measurements_<board>.jsonl`, `report.md`, `remeasure.csv`, `remeasure.png`.

### `seed_pools.py` — starting genomes for the map-initialization study
- **What it does:** builds seven pools of ~200 genomes for the slow-oscillator MAP-Elites (random loops of 2–64 nodes,
  the same in random genomes, coupled loops, loop-biased random genomes, earlier elites, the hand-built rings with
  mutants, the slow erratic finds with mutants) and reports each pool's loop-tangle bins (WORKLOG item 19).
- **Run:** `python tools/studies/seed_pools.py configs/seed_pools` (then `bgm run configs/hw_slow_osc_seed_<pool>.yaml`);
  study 2's ten generators: `--set generators --n 4800 --seed 2` (pools for `configs/seedgen/`)
- **Use it when:** comparing ways of starting a quality-diversity run with pure random sampling.
- **You get:** `pool_<name>.json` = `{"about": …, "genomes": [hex, …]}` (the configs' `seed_genomes`).

### `node_probe.py` — the signal at each node, and what reading it changes (WORKLOG item 18)
- **What it does:** for every node of an evolved analog circuit's output cone (plus two unconnected controls), one at a
  time: (A) moves the output there with the pin gene, (B) adds an extra wire from the node to pin 18 and measures the
  evolved output on pin 27, (C) reads that tap and the output with the edge counter. The knockout study's interleaved
  design and statistics (`ablation.Study`); every bitstream checked with S3, the full S4 and a contention check.
- **Run:** `python tools/studies/node_probe.py build results/<varmax run> runs/node_probe/x` · `analog runs/node_probe/x --board I`
  · `digital …` · `report …` · `figure <png> <folder>,<folder>`
- **Use it when:** you want to know what a circuit carries away from its output, or how invasive a measurement is.
- **You get:** `RESULTS.md` (tables A, B, C), the fabric-map figure; first used in
  [results/2026-12-15_node_probe_varmax](../../results/2026-12-15_node_probe_varmax/README.md).

### `ablation.py` — which parts of an evolved circuit matter (knockout study)
- **What it does:** `auto` runs the whole study unattended: baseline; knock out every node and connection in the
  output's cone one at a time; knock out *groups* of nodes that are not connected to the output (and split a group that
  matters in halves until the responsible node is found); confirm the effects with repeated measurements; write a
  report. Every decision is a fixed statistical rule with its threshold on the command line.
- **Run:** `python tools/studies/ablation.py auto runs/<varmax run> I --out runs/ablation_x`
- **Use it when:** you have an evolved circuit and want to know how it works — or whether "unconnected" parts
  influence it (an evolved circuit may exploit physics that the netlist does not show).
- **You get:** `<out>/report.md`, a figure, `analysis.json` with every effect and its p-value.

### `interleaved.py` — is a small knockout effect real? (drift-proof replication)
- **What it does:** every round measures every condition once in a fresh random order — the original twice (the null)
  and each knockout once — so slow drift (temperature, supply) affects all conditions alike; `analyze` compares each
  knockout with the two originals of the same round.
- **Run:** `python tools/studies/interleaved.py run runs/<run> I --bits <dir of .bin knockouts> --items node_4_4_c0,node_4_4_c1 --rounds 150 --out runs/interleaved_x`
  then `python tools/studies/interleaved.py analyze runs/interleaved_x`
- **Use it when:** an ablation effect is close to the noise, or you suspect drift.
- **You get:** paired effects with confidence intervals and the null (original vs. original) for comparison.

### `build_pair_knockouts.py` — prepare group knockouts for `interleaved.py`
- **What it does:** builds and verifies bitstreams in which chosen nodes are set to a constant (e.g. two nodes at once),
  asserting that each differs from the original only in those nodes' tiles. No hardware.
- **Run:** `python tools/studies/build_pair_knockouts.py runs/<run> runs/bits_x 'pair_c0=4,4;5,6@0'` (quote it: `;`)
- **Use it when:** you want to test combinations of knockouts.
- **You get:** `.bin` files ready for `interleaved.py --bits`.

### `proxy_study.py` — can the digital readout stand in for the analog one?
- **What it does:** compares the digital readout of pin 27 (edge rate, duty; every board has it) with the analog ADC
  variance (needs the J3 wire): `offline` across the circuits of a run, across knockouts and within one circuit;
  `calib` with clocked square waves of known frequency measured both ways; `report` writes figures and a summary.
- **Run:** `python tools/studies/proxy_study.py calib I --out runs/proxy_x`, then `… report --out runs/proxy_x`
- **Use it when:** deciding whether a study can run on unwired boards.
- **You get:** `<out>/report.md` with correlations and figures (journal 24).

### `validate_archive.py` — do a QD archive's elites reproduce?
- **What it does:** re-measures every elite of an oscillation MAP-Elites run with the longer held-out windows and
  checks whether it still oscillates, at the same frequency, in the same cell (winner's curse, mode switching).
- **Run:** `python tools/studies/validate_archive.py runs/<qd run> I --out runs/<qd run>/validated.json`
- **Use it when:** after any QD run on hardware, before trusting its archive.
- **You get:** `validated.json` (per elite: new frequency, consistency, alive, moved?) and a printed summary; feed it
  to `tools/analysis/plot_qd_archive.py --validated`.

### `hw_varmax_remeasure.py` — re-measure the best genome of a VarMax run
- **What it does:** measures the run's best genome n times on a board and summarises it.
- **Run:** `python tools/studies/hw_varmax_remeasure.py runs/<varmax run> I 10`
- **Use it when:** checking whether a VarMax result reproduces (on the same or another board).
- **You get:** the n fitness values and their summary.

### `hw_suite.py` — the user's digital task suite on several boards
- **What it does:** a queue of suite tasks on one board, in sequence (start one process per board), with
  `hw_guard.sh` before every run; the algorithm "arm" is one of `ARMS` in `tools/analysis/sweep_sim.py`, the task keys
  are `SUITE` in the script (`delay8`, `seq10`, `seq101`, `seq1101`, …). Detach it with `setsid nohup`.
- **Run:** `python tools/studies/hw_suite.py microbial32 3 C=seq10,delay8`
- **Use it when:** running many tasks unattended on several boards (journal 21).
- **You get:** run directories `runs/<date>_hw-suite-<task>-<arm>` and a log per board.

### One-off scripts (kept so the journal's numbers can be recomputed)
- `cross_board_genomes.py`, `cross_board_knockouts.py` — the cross-board tables of journal 24 §C (no hardware; read
  `runs/cross/…`). Run from the repository root: `python tools/studies/cross_board_genomes.py`.
- `hw_retest_elites_seq10.py` — re-tests recorded genomes of the first hardware run (journal 20) on boards C and E.
