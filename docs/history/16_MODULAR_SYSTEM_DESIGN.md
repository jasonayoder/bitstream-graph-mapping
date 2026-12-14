# Modular, configuration-driven evolution system — DESIGN DRAFT (for discussion with the user)

Status: **draft 0 (2026-12-01)**. Nothing here is decided; the user wants to be closely involved in the design
and the code. Numbered questions (Q…) collect the decisions needed. Built on everything learned so far
(docs/13–15). Goal: one system in which a configuration file selects every option we have discussed,
new behaviours (tasks) can be added by the user, and both DEAP-style EAs and quality-diversity (QD)
algorithms are supported.

## 1. Goals and non-goals
Goals:
- One experiment = one config file (+ code for any new task) → reproducible, logged, resumable.
- Every option discussed so far is a config value: grid mode, region, size, layers, edges, I/O, clock,
  genome encoding, readout, fitness, sequences, calibration, algorithm, budget, boards, logging.
- Plug-in points for: genome/grid modes, tasks (behaviours + stimuli), measurements/fitness, algorithms
  (DEAP EAs, QD), hardware backends (iCEFARM boards, simulation).
- Safety invariants enforced by the framework, not by each experiment (interlock, health checks,
  reservation handling, stop on anomaly).
- Same verification pipeline for every mode (offline checks before any hardware; staged hardware tests).
Non-goals (for now): changing the firmware or iCEFARM from the framework (those stay manual, user-approved).

## 2. Architecture (layers, each a plug-in interface)
```
config (YAML) ─► Experiment
                  ├─ Substrate      : chip geometry, regions, template builder (routing/IO), safety rules
                  ├─ Representation : grid mode → genome layout ⇄ phenotype (per-candidate bits); model
                  ├─ Task           : stimuli (sequence generator), expected behaviour, measurements wanted
                  ├─ Evaluator      : readout → raw measurements → fitness (+ behaviour descriptors for QD)
                  ├─ Algorithm      : ask/tell (DEAP GA, (1+λ), MAP-Elites, CMA-ME via pyribs, qdpy, …)
                  ├─ Scheduler      : boards pool, batching, re-evaluation, health checks, reservations
                  └─ Recorder       : logs, checkpoints, archives, reports, provenance
```
- **Substrate** (`ice40up5k`): regions (`center`, `full`, explicit), tile/LC tables, span router,
  crossing paths, IO pins (from the measured map), interlock (pins 26/35 never outputs), template cache.
- **Representation** (one class per grid mode): `genome_length()`, `decode()`, `build(template, genome,
  context) → bitstream`, `model(genome, stimulus)` (cell/node-level simulator where loops allow),
  `test_genomes()` (controls, paths, DAGs), `verify(template)` (tracer + pin-sim hooks). Implemented
  modes become: `thompson_cell`, `two_input`, `one_input`, `four_input_alternating`, `four_input_zigzag`,
  each with options (edges dead/torus+fold, layers, inversion, register bit, encoding level).
- **Task**: `stimuli(generation, rng) → list of segments` (today: tone sequences, policies B/C/alt,
  counterbalanced), `measurements_needed`, `score(measurements) → fitness`, `descriptors(measurements)
  → vector` (QD). The tone-discrimination task becomes the first plug-in; the user's new behaviours are
  further plug-ins (Q12).
- **Evaluator**: readout channels (digital high time / edges / dithered, analogue ADC raw/RC when wired),
  settle windows, calibration (per board × representation, measured by a standard procedure), fitness
  variants (raw Thompson, calibrated, dead-band, noise-aware, staged), confirmation re-tests.
- **Algorithm**: common ask/tell interface so EA and QD are interchangeable:
  `ask(n) → genomes`, `tell(genomes, results)`, `state()`/`load()`. Adapters: DEAP toolbox-based GA
  (Thompson GA, (μ+λ), (1+λ)), QD: our own MAP-Elites on DEAP operators (bit genomes), pyribs archives/
  emitters (CMA-ME family; best for continuous parameters), qdpy (discrete-friendly) (Q8–Q10).
- **Scheduler**: multiple boards in parallel (one evaluator worker per board), per-board calibration,
  generation-synchronous (EA) or steady-state/asynchronous (QD) modes, reservation extension, retry,
  health check every N evaluations/chunk, anomaly policy, verifier process pool.
- **Recorder**: one run directory: resolved config, code version (git hash or file hashes), board serials,
  templates' hashes, per-evaluation records (genome, measurements, fitness, descriptors, sequence, board,
  time), checkpoints, QD archive snapshots, reports/plots.

## 3. Configuration file sketch (YAML; names illustrative)
```yaml
experiment: {name: tone_thompson_r3, seed: 20261201, notes: "..."}
substrate:
  device: up5k
  region: {mode: center, size: [10, 10], anchor: top-right}     # center | full | explicit tiles
  surroundings: constant                                          # constant | filler | coevaluate
representation:
  mode: thompson_cell        # thompson_cell | two_input | one_input | four_input_alternating | four_input_zigzag
  edges: {mode: dead_end, constant: {N: 0, S: 0, E: 0, W: 0}}     # or {mode: torus, layout: folded|flat}
  layers: [0]
  options: {output_inversion: true, register_bit: clocked_only, encoding: thompson_level}
io:
  input: {pin: 26, cell: [6, top], face: N, buffer_lc: 6}
  output: {pin: 27, cell: [right, top], face: N}
task:
  name: tone_discrimination
  stimuli: {fa: 1000, fb: 10000, policy: C, segments: 10, seg_ms: 500, seed_mode: per_generation,
            counterbalance: false, settle_ms: 0}
  clock: {enabled: true, div: 1}
evaluator:
  readout: {digital: dithered, analog: none}                     # analog: adc1_raw | adc3_rc (after wiring)
  fitness: {kind: thompson, calibration: per_board, deadband: 0, noise_aware_k: 0}
  descriptors: [duty_mean, log_edge_rate]                        # QD only
algorithm:
  kind: deap_ga                                                  # deap_ga | one_plus_lambda | map_elites | cma_me | qdpy
  params: {pop: 50, elite: 1, selection: linear_rank, pressure: 2.0, cx: one_point, cxpb: 0.7,
           mut: flip_bit, flips_per_genome: 2.7, reevaluate_elite: true}
scheduler:
  boards: [C47D0549D1C3DCA2]                                     # or {count: 2, exclude: [...]}
  chunk_hours: 3
  health_check: every_chunk
  verifier_workers: 3
  stop_on: [anomaly, verifier_refusal, health_fail, deadline]
budget: {deadline: "06:00", max_generations: null, max_evaluations: null}
recorder: {log_segments: true, keep_best_bitstreams: true, archive_snapshot_every: 10}
```
Validation: a schema (e.g. pydantic or jsonschema) rejects unknown keys/invalid combinations before
anything runs (e.g. torus + thompson_cell requires layout flat; zigzag + center → max 11 × 30).

## 4. QD support (what it needs from the rest)
**Library research and recommendation: docs/18 (DEAP operators + pyribs archives/schedulers via a thin adapter; qdpy to watch).**
- **Behaviour descriptors** computed by the task/evaluator from measurements we already have or can add:
  duty per tone, duty difference sign, edge rate (log), oscillation frequency, response latency (if a
  stepped stimulus is added), fraction of active cells (from the genome/phenotype), loop count, analogue
  mean/variance (after wiring), board-to-board difference (multi-board).
- **Archive** (grid/CVT), **emitters** (random bit-flip mutation, crossover from archive, CMA for
  continuous parameters), insertion with **noise handling** (re-evaluation of elites, keep mean of k
  measurements, or "robust" archive), since our measurements are noisy (docs/14).
- **Asynchronous scheduling**: QD is naturally steady-state → better board utilisation (no generation
  barrier); EA mode keeps generations (for the per-generation shared sequence).
- Libraries: pyribs (archives + CMA-ME family, ask/tell; continuous-oriented emitters — bit genomes need a
  custom emitter), qdpy (many QD algorithms, recommended for discrete domains; DEAP compatibility to be
  verified), or our own thin MAP-Elites on DEAP operators. Proposal: own interface + adapters, start with
  our MAP-Elites (simplest for bit genomes), add pyribs/qdpy adapters as needed (Q9).

## 5. Lessons already learned that the framework must encode (docs/14, 15)
- Reservations expire (1 h) → extend each batch; release on every exit path; retry after release.
- Per-candidate bitstreams must keep the `.comment` line (size check); colbuf invariance check.
- Verify every bitstream (S4) before sending; parallel verifier pool; firmware S3 as second layer.
- Fitness pitfalls: abs-value noise bias, constant-high calibration bias, start-up transient (settle
  window), block-shaped sequences + drift (counterbalancing), oscillator variance — so fitness variants and
  confirmation re-tests are first-class features, and raw measurements are always logged.
- Health check per board between chunks; stop at the first unexpected result; separate per-check reporting.
- Never edit code a live run re-imports; version the code per run (frozen copy or hash).
- Offline verification per mode: routing (contention, stray switches), net tracer, pin-sim vs model
  on loop-free genomes, interlock; staged hardware tests (controls → paths → random → calibration → pilot).

## 6. Proposed implementation plan (after design sign-off)
1. Package skeleton (`ehw/` with substrate/representation/task/evaluator/algorithm/scheduler/recorder),
   config schema, CLI (`ehw run config.yaml`, `ehw verify`, `ehw hwtest`, `ehw report`).
2. Port the two working modes (thompson_cell, two_input) + tone task + current fitness variants; reproduce
   r1/r2 behaviour in simulation-backend tests and on one board.
3. Multi-board scheduler (EA synchronous, QD asynchronous).
4. QD: descriptors + own MAP-Elites; then library adapters.
5. Remaining modes (one_input, four_input_alternating, zigzag, torus variants) through the same
   verify/hwtest pipeline.
6. User's new tasks/behaviours.

## 7. Questions for the user
Q1 Config format: YAML (readable, comments) vs TOML vs Python dataclasses? One file per experiment, with
   includes/inheritance (base + overrides)?
Q2 Package layout/name; keep current scripts as references or migrate them?
Q3 Simulation backend: should every mode have a software model good enough to pre-screen candidates (no
   timing), or is hardware the only evaluator?
Q4 Multi-board semantics: one population across boards (faster) or one population per board (board as
   part of the environment)? Board-to-board generalisation as an objective?
Q5 Fitness defaults: which variant (raw / calibrated / noise-aware / dead-band) and which settle /
   sequence policy should be the default for tone tasks?
Q6 Which grid modes first, and which options must be in v1 (torus? multiple layers? surroundings)?
Q7 Genome encodings: keep mode-specific bit strings, or a common "phenotype graph" layer that all modes
   compile from (lets algorithms work on graphs, enables crossover that respects structure)?
Q8 DEAP's role: just operators/toolbox, or also its algorithms (eaSimple etc.)? (We needed a custom loop for
   per-generation sequences and elite re-evaluation.)
Q9 QD library preference: own MAP-Elites first, pyribs, qdpy, or several adapters?
Q10 Which behaviour descriptors interest you for the tone task, and for the new behaviours?
Q11 Asynchronous (steady-state) evaluation acceptable for QD even though it breaks the "same sequence
   per generation" rule? (Alternative: shared sequence per batch.)
Q12 The new behaviours you want to evolve: stimuli (inputs, pins), outputs, measurements, and success
   criteria — this drives the Task interface and possibly firmware needs (more inputs/outputs, analogue).
Q13 Firmware evolution: more outputs/analogue channels (docs/09 §11.5) and temperature — in scope for v1?
Q14 Logging volume and storage (all segments forever? archive snapshots?), and plotting/reporting needs.
Q15 How hands-on in code: you write interfaces and I implement adapters, or I draft modules for review?

## 8. Digital task suite from the user (`docs/references/user/BENCHMARKS_task_suite_2026-12-01.md`) — assessment 2026-12-01
Tasks: delay line (d = 8), sequence/edge detection (10, 101, 1101, 11010), pulse counter (k = 1–3), debouncer
(m = 2, 3), digital tone discrimination (period 8 vs 2/4/16), on 8×8 and 14×14 grids of 2-input LUT tiles
(+ a 4-input arm), scored by balanced accuracy, with held-out validation.
**Verdict: they fit the hardware well and are a better selection signal than the analogue tone task** —
scores are discrete (any input-ignoring output scores exactly 0.5), so the noise biases of docs/14 vanish.
Mapping and what each needs:
| Suite element | Hardware mapping | Status / needed |
|---|---|---|
| 2-input LUT tile, inputs N/E/S/W | mode 1 (docs/15) | done, hardware-tested |
| … or **own output** or **0** | own LC output on an own-tile track; 0 = unconnected pin + LUT folding | small extension of mode 1 (A/B become 3-bit selects); routing check needed |
| optional register | node DFF bit (global clock) | done |
| 4-input arm (W4) | zigzag / alternating modes (docs/13) | to implement (same pipeline) |
| 8×8 grid | center island | fits |
| 14×14 grid | needs 14 columns: full fabric (crosses one RAM column, verified paths) or zigzag full | fits (full fabric) |
| input at tile (0,0), input tile clamped to the driven bit | input-buffer LC as the (0,0) source; place (0,0) next to pin 26 (tiles 17–19, y 30 reach it directly) | template choice |
| output by 8-bit Gray-coded pin gene, anywhere | precompute a span route from every node to pin 27 (one is active per candidate) | to implement (router exists, coverage verified) |
| far-corner arm | fixed output route | easy |
| **cycle-synchronous streams** (input bit per clock, output sampled after each edge) | RP2350 PIO drives the clock (pin 35) as a stepped clock, the input bit on pin 26 before each edge, and samples pin 27 after it; raw bits back to the client, which scores | **new firmware state ("stream") — needs user go-ahead**; interlock unchanged (inputs 26/35, output 27) |
| start state per episode (shared 2-state panel; random per held-out stream) | each tile has a set/reset line (`lutff_global/s_r`) and each FF a bit choosing set-to-1 or reset-to-0 → start state = bitstream bits, applied by pulsing s_r from a global net driven by an extra RP-driven pin (e.g. FPGA 20 = G3, GPIO 22) | needs firmware + **interlock change** (pin 20 becomes an input that must never be driven by the FPGA); a 2-state panel = 2 bitstreams per genome; or simplified: zero start (state after configuration — to verify) + warm-up masking |
| pulse counter **joint scoring** (max over *all* tiles of BA) | only the output pin is observable on hardware (up to 10 digital pins / 7 analogue channels with wiring, docs/09 §11.5) | **not reproducible on hardware**; options: pin-only scoring, a few observed tiles via extra pins, or hybrid (sim for internal tiles — breaks "intrinsic") |
| Step() semantics (settle, register, settle) | true for loop-free and settling circuits at a modest clock; oscillating combinational loops are not deterministic on silicon | a measured reality gap — can be logged as a metric (sim vs hardware) |
| held-out validation | rerun the best genome on new streams/start states | easy in the framework |
| reference circuits (src/test_tasks.cpp) | compile them as hardware controls (delay line, counter, debouncer, seq 101) | ideal positive controls per task |

Throughput: a 16–64-episode evaluation is only 2–8 k clock cycles (ms at MHz rates), so evaluation time is set
by the bitstream load (~1–2 s?) — several times faster than the 5 s tone evaluation.
Cross-validation opportunity: the user's C++ simulator (`evolve_fabric`) and our hardware implement the same
fabric contract → identical genomes can be scored in both (sim-to-hardware transfer as a result).
Questions: Q16 implement own/0 input options for mode 1? Q17 start-state mechanism: s_r + extra pin (firmware +
interlock change) or zero start + warm-up? Q18 pulse counter: pin-only or extra observed pins? Q19 stream clock
rate on hardware (e.g. 1 MHz vs 48 MHz)? Q20 use the C++ simulator as reference model / for pre-screening, and
match its RNG (`ran1`) for identical streams?
