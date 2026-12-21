# tools/analysis — figures, simulation sweeps, warm-start pools (no hardware)

Everything here works on files only: run directories, results, the bgm models. Safe to run at any time.

### `plot_twoin_circuit.py` — draw an evolved circuit
- **What it does:** draws the 8×8 grid of an evolved `twoin` circuit: every node's function, the output's structural
  cone (everything wired into the output) and its functional core (the inputs its truth table really depends on).
- **Run:** `python tools/analysis/plot_twoin_circuit.py runs/<run> circuit.png "seq-detect 10, board C"`
- **Use it when:** you want to see what evolution built, or illustrate a result.
- **You get:** a PNG figure.

### `plot_qd_archive.py` — a quality-diversity archive as a heat map
- **What it does:** x = output frequency (0.1-decade bins), y = nodes in the output cone, colour = consistency of each
  cell's elite; next to it coverage and QD score over the run. With `--validated` the colours are the re-measured values
  and cells whose elite no longer reproduces are marked.
- **Run:** `python tools/analysis/plot_qd_archive.py runs/<qd run> archive.png [--validated runs/<qd run>/validated.json]`
- **Use it when:** after an oscillation MAP-Elites run (and after `tools/studies/validate_archive.py`).
- **You get:** a PNG figure.

### `qd_coverage.py` — how fast a quality-diversity run fills its grid
- **What it does:** for each run, the share of the MAP-Elites grid occupied against the number of circuits generated
  (a cell counts once a circuit that would enter the archive has landed there), one line per board; the title states
  the share of cells a random circuit can reach at all (WORKLOG item 19).
- **Run:** `python tools/analysis/qd_coverage.py coverage.png runs/<date>_<name>-*`
- **Use it when:** comparing ways of populating a map (the map-initialization study).
- **You get:** a PNG figure and a table of final coverage per board.

### `qd4_study.py` — the 4-day QD study, per day and arm
- **What it does:** reads the arms of the chosen days (`configs/qd4/day<N>/order.txt`) and reports the map cells the
  archive holds (after re-measurement) against measurements, at fixed budgets and at the end, the range over boards,
  the recent gain, and re-measured / moved / dropped elites; draws coverage curves and every board's final coverage
  (WORKLOG item 19).
- **Run:** `python tools/analysis/qd4_study.py <out folder> --days 1,2`
- **Use it when:** comparing MAP-Elites recipes run day by day on all boards.
- **You get:** `coverage.png`, `report.md`.

### `seed_study.py` — seed pools against pure random sampling
- **What it does:** reads every evaluation of the seven seed-pool arms and the random baseline (all nine boards) and
  compares them: map coverage against circuits generated, final coverage per board, coverage after the pool alone,
  map rows reached, cells with steady circuits and the slowest steady circuits (WORKLOG item 19).
- **Run:** `python tools/analysis/seed_study.py <out folder>`
- **Use it when:** judging a way of starting a quality-diversity run against random sampling.
- **You get:** `coverage.png`, `report.md`, `slow_steady.csv`.

### `seedgen_study.py` — seed generators against pure random genomes (study 2)
- **What it does:** reads the eleven arms of the seed-generation study (ten generators, no search, and a random
  control) and reports coverage at 1,000 / 2,900 / end, end slope, boards above the control, live share and rows
  reached; draws coverage curves and the rate of new cells (where each method stalls) (WORKLOG item 19).
- **Run:** `python tools/analysis/seedgen_study.py <out folder>`
- **Use it when:** comparing ways of generating starting circuits without a search algorithm.
- **You get:** `coverage.png`, `report.md`.

### `slow_osc_features.py` — which genome features go with slow oscillators
- **What it does:** decodes every live circuit of measured runs and relates its frequency to features computable
  without a board (loop-tangle size, cone size, self-loops, inverting nodes, share of 1 bits) and to the board: rank
  correlations, frequency by tangle size and by board (WORKLOG item 19).
- **Run:** `python tools/analysis/slow_osc_features.py <out folder> runs/<date>_<name>-*`
- **Use it when:** choosing how to bias the starting population of a slow-oscillator search.
- **You get:** `features.csv`, `report.md`, `features.png`.

### `plot_ablation_maps.py` — figures for knockout studies
- **What it does:** (1) a board × knockout matrix (colour = change of the edge rate, cells inside the board's noise floor
  hatched), (2) the fabric map of the evolved circuit with the effect of every knocked-out node, (3) a drift strip.
- **Run:** `python tools/analysis/plot_ablation_maps.py --ablation runs/ablation_x --cross runs/cross_x --interleaved runs/interleaved_x --out results/<dir>`
- **Use it when:** writing up an ablation / interleaved / cross-board study (journal 25).
- **You get:** `matrix.png`, `fabric.png` (and `drift.png` with an interleaved run) in the output folder.

### `draw_analog_wiring.py` — the analog-wiring diagram
- **What it does:** draws the J2/J3 header map with the 7 possible ADC channels from the board's KiCad pad table;
  `--check` re-reads the KiCad file to confirm the table.
- **Run:** `python tools/analysis/draw_analog_wiring.py --check`
- **Use it when:** the wiring plan changes ([analog wiring](../../docs/reference/analog-wiring.md)).
- **You get:** `docs/figures/pico2ice_analog_channels.svg` and `.png`.

### `evolvable_bits.py` — which configuration bits can a genome change at all?
- **What it does:** for twoin 8×8 with pin gene, compiles every input pair of every node, every truth-table bit, the
  register and every pin-gene value (clocked and clockless) and collects every bit that differs from the base genome;
  names each with IceStorm's tile database and flags any IO pin-configuration bit (exit 1 if there is one).
- **Run:** `python tools/analysis/evolvable_bits.py [--json out.json]` (about 2 minutes, no hardware)
- **Use it when:** reasoning about safety from the evolvable bits (WORKLOG item 16).
- **You get:** the count by tile and function (2,400 bits; none a pin-configuration bit) and, with `--json`, the list.

### `hw_vs_model.py` — hardware score vs model score for every evaluation of a run
- **What it does:** reads a hardware run's `config.yaml` and `evaluations.jsonl`, re-simulates every genome with the
  stimulus of its generation, scores it with the same task and compares with the score measured on the board; splits
  the circuits into those whose model settles and those with oscillating loops. No boards needed.
- **Run:** `python tools/analysis/hw_vs_model.py runs/<run> --out results/<run summary folder>`
- **Use it when:** checking that hardware and model agree (digital stream tasks; not the analog tone tasks).
- **You get:** the counts on the terminal, `hw_vs_model.json` (one record per evaluation) and `hw_vs_model.png`.

### `pin_map.py` — every RP2350 ↔ iCE40 signal path, from the board files
- **What it does:** reads the pico2-ice Rev2 KiCad board and schematic and follows every FPGA pin's net to the RP2350
  GPIO (also through a series resistor), the J2/J3 header pads, connector J6 and other parts; also lists every RP2350
  GPIO's connections. GPIO numbers come from the schematic's pin names.
- **Run:** `python tools/analysis/pin_map.py <…/Board/Rev2/pico2-ice.kicad_pcb> --json docs/reference/pin_map.json`
  (the `.kicad_sch` next to it is read too; the files are tinyVision's, not in git)
- **Use it when:** planning wiring, multi-input/multi-output firmware or several circuits per board
  ([pin map](../../docs/reference/pin-map.md)).
- **You get:** the two tables on the terminal, the JSON used by the pin-map page, and with `--figure <png>` a drawing
  of both headers with every pad coloured by what it connects to (`docs/figures/pico2ice_pin_map.png`).

### `sweep_sim.py` — compare algorithm settings in simulation
- **What it does:** one task, several algorithm settings ("arms"), several seeds, in the simulator, without creating
  run directories; runs sequentially (low memory).
- **Run:** `python tools/analysis/sweep_sim.py delay-line '{"d": 4}' 20000 5`
- **Use it when:** choosing an algorithm or its settings before spending board time.
- **You get:** the held-out score per arm and seed, printed.

### `build_qd_seed_pool.py` — warm-start pool for a QD run
- **What it does:** reads the evaluations of earlier pulse-count / oscillation runs, keeps live circuits, computes the
  same behaviour measures and objective as the QD run, and writes one genome per archive cell (the most consistent).
  The QD run re-measures every pool genome on hardware, so old numbers never enter the archive directly.
- **Run:** `python tools/analysis/build_qd_seed_pool.py runs/qd_seed_pool.json runs/<run1>/evaluations.jsonl runs/<run2>/evaluations.jsonl`
- **Use it when:** starting a QD run from what earlier runs found (`seed_genomes:` in the config).
- **You get:** a JSON pool `{"genomes": [...]}` and a printed summary of the cells it covers.
