# configs — experiment definitions (YAML)

**What lives here.** Each YAML file in this folder defines one experiment: *what* is evolved (the **mode**: how a genome
becomes a circuit on the iCE40 FPGA), *for what* (the **task**: stimulus and fitness), *how* (the **algorithm**:
GA or quality-diversity search), *where it is measured* (the **backend**: the simulator, or real boards through
iCEFARM), and *how long* (the **budget**). The example runs in [`../examples/`](../examples/README.md) use the same
format, with more explanation per file.

**How a config is used.**
```bash
bgm validate configs/delay8_fabric8_sim_thompson.yaml                # check it without running anything
bgm run configs/delay8_fabric8_sim_thompson.yaml                     # run it
bgm run configs/delay8_fabric8_sim_thompson.yaml --set seed=2 \
        --set 'task.params={d: 4}' --set budget.generations=100      # override any key from the command line
```
The file is read by [`src/bgm/config/schema.py`](../src/bgm/config/schema.py) (pydantic): every key is checked,
**unknown keys are an error** (no silent typos), and impossible combinations are refused before anything runs (see
[Allowed combinations](#allowed-combinations)). The fully resolved configuration is saved as `config.yaml` in every run
directory, so a run can always be repeated or resumed (`bgm resume <run dir>`).

**How the pieces connect** (one generation of a run):
```mermaid
flowchart LR
    A[algorithm<br/>ask: genomes] --> M[mode<br/>genome → circuit → bitstream]
    M --> B[backend<br/>sim model or board via iCEFARM]
    T[task<br/>stimulus] --> B
    B --> S[task<br/>score: fitness]
    S --> A2[algorithm<br/>tell: fitness]
    S --> D[descriptors<br/>behaviour measures, QD only]
    D --> A2
```

## Files
| File | Experiment |
|---|---|
| [`delay8_fabric8_sim_thompson.yaml`](delay8_fabric8_sim_thompson.yaml) | simulation: an 8-cycle delay line on the 8×8 fabric, Thompson-style GA |
| [`delay8_fabric8_sim_mapelites.yaml`](delay8_fabric8_sim_mapelites.yaml) | simulation: the same task with MAP-Elites over two behaviour measures |
| [`suite_fabric8_own0_pin_microbial.yaml`](suite_fabric8_own0_pin_microbial.yaml) | simulation: the user's digital task suite setup ("core arm"); pick the task with `--set` |
| [`hw_seq10_fabric8_core_microbial.yaml`](hw_seq10_fabric8_core_microbial.yaml) | hardware: the first evolution run on a board (falling-edge detector, stream firmware) |
| [`hw_varmax_fabric8_noinput_clockless.yaml`](hw_varmax_fabric8_noinput_clockless.yaml) | hardware: variance maximisation of an input-free, clockless circuit (analog-wired board I) |
| [`hw_pulsecount_fabric8_noinput_clockless.yaml`](hw_pulsecount_fabric8_noinput_clockless.yaml) | hardware: evolve a circuit that oscillates at a target frequency |
| [`hw_oscillation_me_fabric8_noinput_clockless.yaml`](hw_oscillation_me_fabric8_noinput_clockless.yaml) | hardware: MAP-Elites over free-running oscillators (frequency × circuit size) |
| [`hw_slow_oscillator_me_fabric8_noinput_clockless.yaml`](hw_slow_oscillator_me_fabric8_noinput_clockless.yaml) | hardware, every board (`all`; nine when they ran) (one archive each): MAP-Elites for steady SLOW oscillators — steadiness × slowness, frequency bins fine below 10 kHz × loop-tangle size, elites re-measured |
| [`hw_slow_osc_random_baseline.yaml`](hw_slow_osc_random_baseline.yaml) | hardware, every board (`all`; nine when they ran): the random baseline of the map-initialization study — every candidate a fresh random genome, on the 56 × 8 slow-oscillator grid |
| `hw_slow_osc_seed_<pool>.yaml` (7: `loops`, `loops_bg`, `coupled`, `biased`, `elites`, `rings`, `slow`) | hardware, every board (`all`; nine when they ran): the seed-pool arms of the map-initialization study — identical to the random baseline, but starting from a seed pool in [`seed_pools/`](seed_pools/README.md) (`tools/studies/seed_pools.py`) and then mutating the map's entries |
| [`seedgen/`](seedgen/README.md) (11 configs) | hardware, every board: the seed-generation study — each arm measures only genomes from one generator (no mutation, no earlier circuits) for 1.2 hours, plus a pure-random control |
| [`fullfab/`](fullfab/README.md) (3 configs) | hardware, boards A–F and I: MAP-Elites for steady sub-100 kHz oscillators on the full 22 × 30 fabric, with confirmation before a circuit enters the map; arms: gate_loops start, divider-block start, divider blocks + block-copy mutation |

---

## Top-level settings
| Key | Type (default) | What it does |
|---|---|---|
| `name` | text (required) | Name of the run; the run directory is `<recorder.root>/<date>_<name>`. |
| `seed` | integer (1) | Random seed of the whole run: the algorithm's random choices and the task's training stimuli. Same config + same seed = the same run (in simulation). |
| `mode` | `{name, params}` (required) | How a genome becomes a circuit — see [mode](#mode). |
| `task` | `{name, params}` (required) | What the circuit must do and how it is scored — see [task](#task). |
| `algorithm` | `{name, params}` (required) | The search algorithm — see [algorithm](#algorithm). |
| `backend` | `{name, params}` (`{name: sim}`) | Where genomes are evaluated: `sim` (model, no hardware) or a hardware backend — see [backend](#backend). |
| `descriptors` | list of names (`[]`) | Behaviour measures for quality-diversity algorithms (one per archive axis) — see [descriptors](#descriptors). Required by QD algorithms, ignored by GAs. |
| `budget` | see [budget](#budget) (required) | When the run stops. |
| `clocked` | true/false (true) | Whether the FPGA's clock is used. `false` = clockless circuits: registers are disabled in the genome decoding and the backend runs the board without a clock (input-free tasks like `varmax`, `pulsecount`, `oscillation`). |
| `seed_references` | true/false (false) | Start the population with the hand-built reference circuit for the task and mode, if one exists (`src/bgm/tasks/references.py`) — a control that the setup can represent a solution. |
| `seed_genomes` | list of paths (`[]`) | Start the population from earlier results: a run directory or `best.json` (its best genome), or a pool file `{"genomes": [hex, …]}`. The genome length must match the mode. |
| `seed_mutants` | integer (0) | For each genome from `seed_genomes`, add this many mutated copies (up to the population size). |
| `seed_flips` | number (2.0) | Expected number of flipped bits in each mutated copy. |
| `validate_every` | integer (10) | Every N generations, evaluate the current best genome on the **held-out** stimulus (not used for selection) and record it in `validation.jsonl`. 0 = only at the end. "Solved" is decided on held-out results. |
| `schedule` | `sync` / `async` (`sync`) | `sync`: one batch per generation. `async` is reserved for quality-diversity algorithms and **not implemented yet** (accepted by the checker, the runner always runs synchronously). |
| `boards` | see [boards](#boards) | Which boards a hardware backend uses. |
| `recorder` | see [recorder](#recorder) | What is written to the run directory. |
| `oscillation` | see [oscillation](#oscillation) | What to do with genomes whose simulated output never settles (sim only). |
| `notes` | text (`""`) | The run's **question**, written before it starts ("Does … reach … within …?"); kept with the run and used by `bgm results` as the Question of the results README. An agent starting a run for a person paraphrases the person's goal and, after confirmation, writes it here. |

### budget
At least one of `generations`, `evaluations`, `wall_hours` must be set; the run stops at whichever comes first.

| Key | Type (default) | What it does |
|---|---|---|
| `generations` | integer or null (null) | Stop after this many generations. |
| `evaluations` | integer or null (null) | Stop after this many genome evaluations (useful to compare algorithms with different population sizes). |
| `wall_hours` | number or null (null) | Stop after this much evaluation time (hours; time spent in evaluations, which is what a hardware run costs). |
| `stop_when_solved` | true/false (false) | Stop early as soon as a held-out validation reports the task as solved. |

### boards
| Key | Type (default) | What it does |
|---|---|---|
| `serials` | list (`[]`) | The boards to use: board **letters** of the local lab (`A`…`I`, mapped through `lab/yatima/boards.yaml`) or full serial numbers, or `all` = every board of `boards.yaml` not marked `removed` (configs that mean "every board" use it, so they keep working when a board leaves the lab). Required by hardware backends; the run reserves exactly these boards in iCEFARM. |
| `strategy` | `pool` / `per_board` (`pool`) | `pool`: one population, evaluations shared round robin over all listed boards. `per_board`: `bgm run` starts one independent run per board (useful to compare boards). |

### recorder
| Key | Type (default) | What it does |
|---|---|---|
| `root` | path (`runs`) | Parent folder of the run directories (not in git). |
| `checkpoint_every` | integer (1) | Save a checkpoint every N generations, so `bgm resume` can continue after an interruption. |
| `record_evaluations` | true/false (true) | Write every evaluation (genome, fitness, measures, metrics) to `evaluations.jsonl`. Turn off only for very long simulation runs where the file would be huge. |

### oscillation
Only relevant for the `sim` backend: evolved circuits can contain combinational feedback loops whose simulated output
never settles; real hardware would oscillate or settle unpredictably.

| Key | Type (default) | What it does |
|---|---|---|
| `policy` | `keep` / `penalize` (`keep`) | `keep`: use the model's (order-dependent) output anyway. `penalize`: give such genomes the fitness `value` — avoids evolving circuits that only work in the simulator. |
| `value` | number (0.0) | The fitness given to non-settling genomes with `policy: penalize`. |

---

## mode
*Background for students: [Learn — fabric modes](../docs/learn/fabric-modes.md).*

The mode decides how a genome (a bit string) maps onto the FPGA fabric: which logic tiles hold nodes, what each node
computes, how nodes connect, where the input (FPGA pin 26) and output (pin 27) are. The algorithm never sees the
fabric, and the backend never sees the genome; the mode translates between them. Background:
[architecture](../docs/reference/architecture.md). Used by all runs: `twoin` (most runs use `preset: fabric8`).

#### `twoin`
One 2-input node per logic tile on a square grid; each node reads two of its neighbours (N, S, E, W — or, with
`news_own_zero`, also its own output or a constant 0), applies any 2-input function, optionally through a register.
Genome per node: input A, input B, a 4-bit truth table, a register bit (9 or 11 bits), plus 8 bits with `pin_gene`.

| Param | Type (default) | What it does |
|---|---|---|
| `preset` | `fabric8` / `fabric` / null (null) | `fabric8`: the standard 8×8 grid (tiles x 17…10, y 30…23), input node (0, 0) clamped to the input, output node (7, 7) — what every recent experiment uses. Sets `cols`, `rows`, `in_node`, `out_node`, `clamp_input`. |
| `cols` | list of x positions (the 22 logic columns 1–24 except the RAM columns 6 and 19) | Physical x of each logical column u. |
| `rows` | list of y positions (1…30) | Physical y of each logical row v. |
| `node_lc` | 0–7 (0) | Which logic cell (LC) inside each tile holds the node. |
| `buf_lc` | 0–7 (7) | The LC used as a buffer for the input pin in the input node's tile (must differ from `node_lc`). |
| `in_node` | (u, v) (top row, at x 15 if present, else column 0) | The node that receives the input signal. |
| `out_node` | (u, v) (top row, at x 18 if present, else the last column) | The node routed to the output pin (with `output: fixed`). |
| `edge_const` | 0/1 (0) | The value a node reads when it points off the edge of the grid. |
| `clamp_input` | true/false (false) | The input node's output *is* the input bit (its genome is ignored) — the user's "fabric contract". |
| `no_input` | true/false (false) | Input-free experiments: no route from pin 26 at all, nothing clamped (`varmax`, `pulsecount`, `oscillation`). |
| `inputs` | `news` / `news_own_zero` (`news`) | Input choices per node: 4 neighbours (2-bit codes), or 8 codes (3 bits) from `input_codes`. |
| `input_codes` | 8 entries of N, S, E, W, own, 0 (N, S, E, W, own, 0, 0, 0) | The meaning of the 8 codes with `news_own_zero`. |
| `output` | `fixed` / `pin_gene` (`fixed`) | `fixed`: the output is `out_node`. `pin_gene`: 8 extra genome bits (two Gray-coded 4-bit fields) choose which node drives the output pin, so evolution also picks where the output is. |

#### `onein`
One node per tile, but each node reads only **one** neighbour (chosen by the genome) and applies a 1-input function
(identity, NOT, constant 0 or 1); 5 bits per node (6 with `news_own_zero`).

| Param | Type (default) | What it does |
|---|---|---|
| `W`, `H` | integers (8, 8) | Grid size in nodes. |
| `x0`, `y0` | integers (10, 23) | Tile of node (0, 0). |
| `layer` | 0–7 (0) | The LC holding the node. |
| `buf_lc` | 0–7 (7) | The LC buffering the input pin. |
| `in_node`, `out_node` | (u, v) ((0, 0); (W−1, H−1)) | Input and output nodes. |
| `edge_const` | 0/1 (0) | Value read off the grid edge. |
| `clamp_input` | true/false (true) | The input node outputs the input bit. |
| `inputs`, `input_codes` | as in `twoin` | Input choices per node. |
| `output` | `fixed` / `pin_gene` (`fixed`) | As in `twoin`. |

#### `zigzag`
4-input nodes at 100 % density: rows run horizontally and the "north" step zigzags with period 3, so every tile is
used; each node is a full 4-input truth table (16 bits) plus a register bit. Params: `W`, `H` (8, 8), `x0`, `y0`
(11, 23), and any of the `onein` options above (`layer`, `buf_lc`, `in_node`, `out_node`, `edge_const`,
`clamp_input`, `output`).

#### `alt4`
4-input nodes on a square grid at 50 % density: the LC alternates with the column parity. Params: `W`, `H` (8, 8),
`x0`, `y0` (10, 23), `layer` (0, even), `buf_lc` (7), and the `onein` options above.

#### `thompson`
Thompson-style cells after his 1996 tone discriminator (an XC6200 cell restricted to nearest neighbours): each cell
has a function unit F and four output multiplexers N/S/E/W, 19 bits per cell; routing is fixed, a genome only changes
logic and register bits. Used for the analog tone task.

| Param | Type (default) | What it does |
|---|---|---|
| `W`, `H` | integers (10, 10) | Block size in cells. |
| `x0`, `y0` | integers (9, 21) | Tile of cell (0, 0). |
| `roles` | 5 distinct LCs (0, 1, 2, 3, 4) | Which LC plays F, N, S, E, W in every tile. |
| `buf_lc` | 0–7, not in `roles` (6) | The LC buffering the input pin. |
| `in_u` | 0…W−1 (6) | Column of the input cell (top row). |
| `inv` | true/false (true) | Output multiplexers connect "via an inversion" (Thompson's cell); `false` = plain. |
| `edge_const` | 0/1 (0) | Value read on dead-end faces. |

---

## task
The task supplies the stimulus (training stimuli change every generation; a fixed **held-out** stimulus decides
"solved") and turns the measured output into a fitness between 0 and 1. *Digital* tasks need the `clocked-digital-stream` backend
(or `sim`), *analog* and frequency tasks the `timed-analog-measurement` backend.

Shared by the digital tasks: `train_episodes` (episodes per generation), `heldout_episodes` (episodes of the held-out
test), `cycles` (clock cycles per episode); fitness = balanced accuracy of the output over the scored cycles.

#### `delay-line`
Output = the input delayed by `d` cycles. Params: `d` (0…32, default 8), `train_episodes` (16), `heldout_episodes`
(64), `cycles` (128).

#### `seq-detect`
Output 1 exactly when the last input bits equal `pattern`. Params: `pattern` (binary text starting with 1, length 2…8,
default `"1101"`; quote it in YAML), `train_episodes` (32), `heldout_episodes` (64), `cycles` (128).

#### `pulse-counter`
Output = bit `k` of the number of 1s seen since reset. Params: `k` (0…5, default 2); `scoring`: `pin` (balanced
accuracy of the output pin), `joint` (also rewards intermediate counter stages; needs per-node traces, so **sim only**),
`auto` (joint where possible, else pin; default); `reset`: `stream` (count from the start of the stream — the only
option on hardware; default) or `episode` (reset at every episode; sim only); `train_episodes` (16),
`heldout_episodes` (64), `cycles` (128).

#### `debounce`
Output follows the input only after it has been stable for `m` cycles (glitch filter). Params: `m` (2…8, default 2),
`train_episodes` (16), `heldout_episodes` (64), `cycles` (128).

#### `tone-discrim`
Digital version of tone discrimination: square-wave inputs of period 2, 4, 8 or 16 cycles; output high iff the period
equals `target`. Params: `target` (8), `cycles` (96 per presentation), `warmup` (32 unscored cycles at the start of
each presentation), `heldout_per_period` (16 held-out presentations per period).

#### `tone-analog`
Thompson's analog tone discriminator on hardware (`timed-analog-measurement` backend): the board plays tone A (`fa` Hz) and tone B (`fb`
Hz) into the circuit in segments and measures how long the output is high in each; the circuit should be high for
one tone and low for the other.

| Param | Type (default) | What it does |
|---|---|---|
| `fa`, `fb` | Hz (1000, 10000) | The two tones. |
| `sequence` | `counterbalanced` / `thompson` / `random` (`counterbalanced`) | Segment order: ABBA/BAAB blocks in seeded random order (cancels slow drift), Thompson's 5 A + 5 B in random order, or random lengths with equal total time per tone. A new sequence every generation. |
| `blocks` | integer (3) | Number of counterbalanced blocks per training evaluation. |
| `heldout_blocks` | integer (6) | Blocks in the held-out evaluation. |
| `seg_us` | µs (500000) | Length of one segment. |
| `settle_us` | µs (50000) | Unscored time at the start of each segment (the circuit settles after the tone changes). |
| `fitness` | `noise_aware` / `thompson` (`noise_aware`) | `noise_aware`: \|mean_A − mean_B\| − `z` × standard error (does not reward differences that are only readout noise). `thompson`: Thompson's original normalised measure. Both are always reported. |
| `z` | number (2.0) | How many standard errors `noise_aware` subtracts. |
| `k1`, `k2` | numbers (1.0, 1.0) | Calibration factors for the high-time levels of tone A and tone B (1 = none). |

#### `varmax`
Variance maximisation: no input, usually no clock (`clocked: false`, mode `no_input: true`); the board samples the
output pin through the ADC (needs an analog-wired board, see [analog wiring](../docs/reference/analog-wiring.md));
fitness = mean |difference| of consecutive samples (the output should change as much as possible).

| Param | Type (default) | What it does |
|---|---|---|
| `seg_us` | µs (200000) | Length of the measurement segment. |
| `settle_us` | µs (100000) | Unscored time at its start (must be < `seg_us`). |
| `vdec` | 1…100000 (25) | Decimation of the 250 kS/s ADC stream: 25 → 10 kS/s, the rate of iCEFARM's own VarMax. |
| `normalise` | true/false (true) | Report the fitness divided by 4095 (0…1) instead of raw ADC counts. |
| `solved_at` | number or null (null) | Fitness at which the task counts as solved (null: never — open-ended). |

#### `pulsecount`
Evolve a circuit whose output oscillates at `target_hz` (no input, usually no clock). The board counts rising edges
on the output pin in hardware-timed windows. Fitness rewards the **worst** window's log error, so the frequency must
also be stable.

| Param | Type (default) | What it does |
|---|---|---|
| `target_hz` | Hz, 1…24 000 000 (1 000 000) | The target frequency. |
| `lead_us` | µs (100000) | Unscored lead segment after configuration (settling). |
| `windows`, `window_us` | count, µs (5, 200000) | Scored training windows. |
| `heldout_windows`, `heldout_window_us` | count, µs (10, 500000) | Longer held-out windows that decide "solved". |
| `tol` | relative error (0.03) | Width of the fitness peak: about ±`tol` from the target gives half of the peak. |
| `solved_tol` | relative error (0.03) | Solved when every held-out window is within this relative error. |
| `e_dead` | number (12.0) | Log error assigned to a window with no edges at all (a dead circuit). |

#### `oscillation`
For quality-diversity runs over free-running oscillators (no target frequency): objective = consistency of the
frequency over the windows, `1 / (1 + spread / spread_scale)` with spread = max/min − 1. Params: `lead_us` (100000),
`windows` (5), `window_us` (200000), `heldout_windows` (10), `heldout_window_us` (500000), `spread_scale` (0.01:
1 % spread gives objective 0.5), `min_hz` (1000: a circuit with a dead window or a mean frequency below this gets
objective −1, so a `threshold_min: 0.0` archive never keeps it), `slowness_exp` (0 = off) and `slowness_ref_hz`
(1000): the objective is multiplied by `(slowness_ref_hz / f) ** slowness_exp`, so among equally steady circuits
the slower one wins (0.1: 0.79 at 10 kHz, 0.50 at 1 MHz).

---

## algorithm
*Background for students: [Learn — algorithms](../docs/learn/algorithms.md).*

Every algorithm gets `n_bits` (genome length, from the mode), `seed` (from the top level) and `initial` (genomes from
`seed_genomes` / `seed_references`) from the runner — do not set them in the config. "Flips" are expected flipped
bits per mutated genome.

#### `microbial`
Harvey's microbial GA on a ring: pairs of nearby individuals compete; the loser copies genes from the winner and
mutates. Simple, steady, robust on noisy hardware fitness. Params: `pop` (32), `radius` (2: partners within this ring
distance), `infection` (0.5: probability that the loser copies each gene of the winner), `flips` (2.0).

#### `thompson_ga`
Generational GA as in Thompson (1996) and the legacy runs: linear rank selection, one-point crossover, mutation, one
elite. Params: `pop` (50), `cxpb` (0.7: crossover probability), `flips` (2.7), `reevaluate_elite` (true: the elite is
measured again every generation — on noisy hardware a lucky measurement cannot stay on top forever).

#### `tournament_ga`
Generational GA with tournament selection. Params: `pop` (50), `k` (3: tournament size), `cxpb` (0.5), `crossover`
(`one_point` / `two_point` / `uniform`, default `two_point`), `flips` (2.0), `elites` (1: best copied unchanged).

#### `mu_plus_lambda`
(μ + λ): `lambda_` offspring by crossover (probability `cxpb`) or mutation; the `mu` best of parents and offspring
survive. Params: `mu` (20), `lambda_` (40), `cxpb` (0.3), `flips` (2.0).

#### `one_plus_lambda`
(1 + λ) with neutral drift: the best of `lambda_` mutants replaces the parent if it is at least as fit. Params:
`lambda_` (4), `flips` (2.0).

#### Quality-diversity algorithms (`map_elites`, `cma_mae`, `novelty`, `dns`)
They keep an archive of diverse solutions indexed by the [descriptors](#descriptors) instead of one population.
Shared params: `batch_size` (32 genomes per generation per emitter), `emitters` (1), `flips` (2.0), `cxpb` (0.3),
`crossover` (`one_point`), `measure_ranges` (the range of each descriptor axis; default: the descriptors' declared
ranges — set only to zoom in), `random_init` (0: random genomes only while the archive is empty, i.e. one batch; N:
random genomes until each emitter has produced N, then mutation — the random phase of MAP-Elites), `block_copy` (0:
off; e.g. 0.2: that share of the offspring is made by copying a random rectangle of grid nodes to another place
instead of bit-flips — a duplication, which can repeat a working sub-circuit because node inputs are relative; if the
output node is in the block the output may move with it), `block_grid` (`[columns, rows, bits per node]` of the
genome, required with `block_copy`, e.g. `[22, 30, 11]`), `block_max` (`[12, 8]`: largest block), `block_stage`
(`[width, height, ax, ay]`: a share `block_stage_share` (0.5) of the duplications repeats the block in which the
output node sits at column ax, row ay, one block width to the right, and moves the output onto the copy — for the
divider tile `[4, 6, 3, 3]` this adds one halving to a chain).

#### `map_elites`
A grid archive: one cell per combination of descriptor bins; a genome enters if its cell is empty or it beats the
occupant. Params: `dims` (cells per axis, e.g. `[46, 16]`; default `[10, 10]`), `threshold_min` (minimum objective to
enter the archive; e.g. 0.0 keeps dead circuits out when their objective is −1), `reevaluate` (0: off; e.g. 0.2 adds
20 % to each batch to re-measure archive elites, least-measured first: an elite keeps the worst objective it ever had
and moves to the cell of its newest measurement, so a lucky measurement on noisy hardware cannot hold a cell),
`confirm` (0: off; N: oscillation tasks only — a newcomer that would take a cell is measured N more times and enters
only if every measurement is alive and the frequencies of all windows of all measurements agree within
`confirm_spread` (0.03); it enters with its worst objective, in the cell of its median measurement; with `confirm`
a re-measured elite keeps its cell, and is removed if it is dead or has left the frequency range it entered with by
more than `evict_spread` (default twice `confirm_spread`); `confirm_scale` (off; e.g. 0.03): the archive objective
becomes the worst measured objective / (1 + range of all the circuit's windows / `confirm_scale`), so with a wide
`confirm_spread` (e.g. 0.2) imperfect circuits may enter and a more consistent one replaces a looser one in a cell. Why: without it, erratic circuits fill the slow cells —
0 of 883 elites below 100 kHz were confirmed in the 4-day study).

#### `cma_mae`
MAP-Elites with a soft archive threshold that drifts toward the best objective (CMA-MAE's annealing; the CMA part is
replaced by bit-flip emitters because genomes are binary). Params: `dims` ([10, 10]), `learning_rate` (0.01),
`threshold_min` (0.0).

#### `novelty`
Novelty search: keeps genomes whose behaviour is far from what the archive has seen. Params: `k_neighbors` (15),
`novelty_threshold` (0.05), `local_competition` (false; true = novelty search with local competition, NSLC).

#### `dns`
Dominated Novelty Search with a fixed-size archive. Params: `capacity` (256), `k_neighbors` (3).

---

## backend
*Background for students: [Learn — measurement](../docs/learn/measurement.md).*

Where a genome is evaluated. Every backend gets the mode and `clocked` from the runner; hardware backends get
`serials` from `boards.serials`.

#### `sim`
The Step() model of the compiled circuit — no hardware; the same bitstream the boards would get is decoded and
simulated (bit-for-bit equal to the boards for settling circuits, checked on hardware).

| Param | Type (default) | What it does |
|---|---|---|
| `settle_iters` | integer (20) | Sweeps through the combinational network per clock cycle before the output is read; non-settling genomes are flagged (see [oscillation](#oscillation)). |
| `workers` | integer (1) | Parallel processes. |
| `tone_hz` | Hz (100000) | For the analog tone task: the simulated clock at which the tone is sampled (a digital approximation; clockless circuits cannot be predicted). |
| `clocked` | from the top level | (set by the runner) |

#### `clocked-digital-stream`, `timed-analog-measurement`, `varmax` (hardware, through iCEFARM)
`clocked-digital-stream` = digital tasks (stepped clock, one input bit per cycle, the output sampled after each cycle;
iCEFARM state and firmware of the same name — see `firmware/clocked-digital-stream/`). `timed-analog-measurement` =
analog tone, pulse-count, oscillation and variance tasks (tones, hardware-timed counters, ADC; state and firmware of the
same name — `firmware/timed-analog-measurement/`). `varmax` = iCEFARM's own `variance` state, kept only for comparison
(it once hung a board — prefer `timed-analog-measurement` with task `varmax`). **Former names:** `stream` and `tone`
(before 2026-12-12) are still accepted and translated on load, so old configs and run directories keep working; with
a worker image from before the rename, set `BGM_OLD_STATE_NAMES=1`. Every bitstream is checked before it is sent: the client-side verifier
(the client verifier, safety rule S4) refuses any design that would drive the pins the RP2350 drives (FPGA pins 26 and 35), and the
firmware checks again (the firmware interlock, S3) — see [operations](../docs/guide/operations.md).

Shared params:

| Param | Type (default) | What it does |
|---|---|---|
| `url` | URL (`http://localhost:8080`) | The iCEFARM control server. From another machine (e.g. a GLaDOS runner) use `http://yatima.csse.rose-hulman.edu:8080`: bgm then reaches the workers at the same host, because iCEFARM hands out their addresses as `localhost` (`worker_url_for` in `bgm.backends.icefarm`). |
| `workers` | integer or null (null: one per CPU, up to 4) | Worker processes that compile the batch's bitstreams and run the full safety decode (S4) in parallel (36.8 → 9.9 ms per circuit with 4 on yatima). |
| `result_timeout` | seconds (120) | How long to wait for a batch's results before failing the evaluation. |
| `reserve_tries` | integer (20) | Attempts to reserve the boards before giving up. |
| `health_check` | true/false (true) | Run the board health check at the end of the run and after any anomaly. |
| `workdir` | path or null (null: a temporary folder) | Where bitstreams are built before sending. |
| `safety` | `fast` / `full` (`fast`) | `fast`: with a validated safety mask for this template (`bgm safety build`), bitstreams that differ from the verified base only in bits a genome can change skip the slow full decode (S4); `full`: S4 on every bitstream. S3 always runs. [Safety checks](../docs/guide/safety-checks.md). |
| `safety_sample` | integer (100) | With `safety: fast`, the first and every N-th bitstream still get the full check; a disagreement stops the run. |
| `client_factory` | (tests only) | Replaces the iCEFARM client with a fake in unit tests. |
| `serials`, `clocked` | from `boards.serials` and the top level | (set by the runner) |

`clocked-digital-stream` only:

| Param | Type (default) | What it does |
|---|---|---|
| `hz` | 125000 / 250000 / 500000 / 1000000 (1000000) | Rate of the stepped FPGA clock (input bits per second). |
| `outs` | list of FPGA pins or null (null: pin 27 only) | Sample several output pins (27, 18, 19, 20, 21, 23, 25, 9, 11); the bitstream check then allows exactly these outputs. |
| `upload` | `patch` / `full` (`patch`) | `patch` (the default since 2026-12-15, firmware v4): each board gets the verified base once, then only the bytes in which a circuit differs from it — 0.061 instead of 0.231 s per circuit; falls back to `full` by itself if a board's firmware cannot take patches. `full`: the whole 104,090-byte bitstream every time. [Timing](../timing/bram/README.md). |

`timed-analog-measurement` only:

| Param | Type (default) | What it does |
|---|---|---|
| `tonesrc` | `gpout` / `pwm` (`gpout`) | How the tone is generated for `tone-analog`: `gpout` = a clock generator with an odd divider, dithered against the sampler (no phase locking — the default since 2026-11-28); `pwm` = the PWM unit, locked to the sampler. The input-free tasks always send `tonesrc=none`. |
| `report` | `high` / `edges` / `tone_edges` / `adc` (`high`) | Which per-segment value the firmware puts first on its result line (`tone-analog` uses the high time; `pulsecount`/`oscillation` always request edges). |
| `upload` | `full` / `patch` (`full`) | `patch`: the boards are reserved in the state `timed-analog-measurement-patch` (firmware v5) and get the verified base once, then only the bytes that differ — 0.049 instead of 0.219 s per circuit with 2 ms windows, 1.151 instead of 1.314 s with 1.1 s windows. [Timing](../timing/bram/README.md). |

`varmax` has no extra params.

---

## descriptors
Behaviour measures for quality-diversity algorithms; each maps an evaluation to a number in a fixed range (the
archive axis). Some need data only the simulator has ("needs").

| Name | Range | Needs | What it measures |
|---|---|---|---|
| `toggle_rate` | 0–1 | output stream | Fraction of cycles on which the output changes. |
| `duty` | 0–1 | output stream | Fraction of cycles with output 1. |
| `registered_fraction` | 0–1 | genome | Fraction of nodes that are registered. |
| `active_fraction` | 0–1 | genome | Fraction of nodes the output depends on (structurally). |
| `active_registered_fraction` | 0–1 | genome | Fraction of the output's cone that is registered. |
| `comb_loops` | 0–1 | genome | 1 if the circuit has a combinational (unregistered) feedback loop. |
| `node_activity` | 0–1 | node traces (**sim only**) | Mean toggle rate over all nodes. |
| `log_freq` | 3.0–7.6 | task metrics (`pulsecount`/`oscillation`) | log10 of the output frequency in Hz (1 kHz … 40 MHz); equal bins are logarithmic frequency bins. |
| `log_spread` | −4–2 | task metrics | log10 of the window-to-window frequency spread. |
| `cone_size` | 0.5–16.5 | genome | Number of nodes wired into the output (16 and more share the last bin). |
| `freq_bin_slow` | 0–34 | task metrics | Frequency bin with fine bins at the slow end (use `dims` 34): 1–10 kHz in 0.05-decade bins, 10–100 kHz in 0.1-decade bins, 100 kHz–3.16 MHz in 0.5-decade bins, one bin above. |
| `freq_bin_slow56` | 0–56 | task metrics | Frequency bin, fine at the slow end and stepped all the way up (use `dims` 56): 1–10 kHz in 0.05-decade bins, 10 kHz–40 MHz in 0.1-decade bins. |
| `loop_tangle` | 0–8 | genome | Size of the output's loop tangle (largest set of nodes in the output's cone that all feed back to each other) in 8 doubling bins (use `dims` 8): 0, 1, 2, 3–4, 5–8, 9–16, 17–32, 33–64 nodes. |
| `loop_tangle11` | 0–11 | genome | `loop_tangle` for large fabrics (the full 22 × 30 grid has 660 nodes): the size of the output's loop tangle in 11 doubling bins (use `dims` 11): 0, 1, 2, 3–4, 5–8, 9–16, 17–32, 33–64, 65–128, 129–256, 257 and more nodes. Used by `configs/fullfab/` (WORKLOG item 22). |

## Allowed combinations
The checker refuses, before anything runs:
- digital tasks on the `timed-analog-measurement` backend, and analog/frequency/variance tasks on
  `clocked-digital-stream` (each firmware measures different things); `pulsecount`/`oscillation` only on
  `timed-analog-measurement`; `varmax` only on `timed-analog-measurement` or `varmax`;
- descriptors that need an output stream with analog, frequency or variance tasks (they have none), and descriptors
  that need node traces on hardware;
- `pulse-counter` with `scoring: joint` on hardware (needs node traces);
- quality-diversity algorithms without descriptors; `schedule: async` with a GA;
- a hardware backend without `boards.serials`;
- unknown names anywhere (the error lists the known ones).
`varmax` with `clocked: true` is allowed but warned about (testing only).
