# Using bgm

`bgm` runs evolution experiments from one YAML file: fabric mode × task × algorithm × backend.

```bash
bgm list                                   # registered modes, tasks, algorithms, backends, descriptors
bgm validate configs/delay8_fabric8_sim_thompson.yaml
bgm run configs/delay8_fabric8_sim_thompson.yaml --set seed=7 --set budget.generations=50
bgm resume runs/2026-12-02_delay8-fabric8-sim   # continue from the last checkpoint
bgm report runs/2026-12-02_delay8-fabric8-sim --plot   # summary + fitness.png
bgm safety status configs/hw_seq10_fabric8_core_microbial.yaml   # does this hardware config use the fast safety check?
bgm safety build configs/hw_seq10_fabric8_core_microbial.yaml    # build + validate its safety mask (minutes; once)
```

## Configuration

```yaml
name: delay8-fabric8-sim            # run directory runs/<date>_<name>
seed: 1                             # also seeds the training corpus (task offset added)
mode: {name: twoin, params: {preset: fabric8, inputs: news_own_zero, output: pin_gene}}
task: {name: delay-line, params: {d: 8}}
algorithm: {name: thompson_ga, params: {pop: 50, cxpb: 0.7, flips: 2.7}}
backend: {name: sim, params: {settle_iters: 20, workers: 1}}
descriptors: [registered_fraction, toggle_rate]   # required by QD algorithms
budget: {generations: 300, evaluations: null, wall_hours: null, stop_when_solved: true}
validate_every: 10                  # held-out score of the best genome
seed_references: false              # put the task's reference circuit in the first population (control)
oscillation: {policy: keep, value: 0.0}   # sim: 'penalize' scores genomes whose output never settles
clocked: true                       # false = clockless fabric (registers disabled, no clock on pin 35)
boards: {serials: [I], strategy: pool}    # hardware: board letters of lab/<lab>/boards.yaml (or serials)
seed_genomes: [runs/<run dir>]      # start from evolved circuits: run dirs / best.json, or a pool {"genomes": [hex, ...]}
seed_mutants: 31                    # + mutated copies of each seed (seed_flips: expected flipped bits, default 2)
```
Hardware-only free-running tasks (`timed-analog-measurement` backend, `no_input: true` layouts, `clocked: false`): `varmax` (ADC1 variance,
analog board), `pulsecount` (`target_hz`: worst-window log error of the output frequency), `oscillation` (objective =
consistency of the frequency; for QD with the descriptors `log_freq`, `log_spread`, `cone_size`; MAP-Elites
`threshold_min: 0` keeps dead circuits out of the archive). Worked examples: [`examples/`](../../examples/README.md).

Invalid combinations are refused at load time (unknown names or keys, QD without descriptors, trace-based
descriptors or joint pulse-counter scoring on hardware, async scheduling for a GA, hardware without boards).

## What is available (v1 status)

| Part | Available | Notes |
|---|---|---|
| Modes | `twoin`, `thompson`, `onein`, `zigzag`, `alt4` | `twoin`: presets `fabric8` (8×8 digital fabric, clamped input at (0,0)) and full fabric (default, 22×30, RAM-column span crossings); `inputs: news \| news_own_zero`; `output: fixed \| pin_gene`. `thompson`: stage-7 cells (10×10 at (9,21), bit-identical to legacy). `onein`/`zigzag`/`alt4`: one logic island, dead-end edges, same I/O options (`onein` also own/0). Torus and multi-island layouts for these: later |
| Tasks | `delay-line`, `seq-detect`, `pulse-counter`, `debounce`, `tone-discrim`, `tone-analog` | digital: the user's suite protocol (seed offsets, episodes, masks, fitness; Python RNG instead of ran1). `tone-analog`: Thompson's task on the `tone` firmware, noise-aware fitness (|ΔA−B| − 2·SE), settle window, counterbalanced ABBA/BAAB sequences, raw + calibrated Thompson values logged |
| Algorithms | `thompson_ga`, `mu_plus_lambda`, `one_plus_lambda`, `tournament_ga`, `microbial`, `map_elites`, `cma_mae`, `novelty`, `dns` | DEAP operators with private RNG state; pyribs 0.12.2 archives |
| Backends | `sim`, `stream`, `tone` | `sim`: compiled Step() model of the output cone (~14 ms per 2,048-cycle evaluation on 8×8; tone task sampled at `tone_hz`). `stream`/`tone`: iCEFARM; every bitstream passes S3 + S4 before sending, reservation extended per batch, boards `pool` (round robin) or `per_board` (one process per board), health checks at the end and after any anomaly. Hardware stages: `tests/hw` (`BGM_HW_SERIAL=… pytest -m hw tests/hw -x`) |
| Descriptors | `toggle_rate`, `duty`, `registered_fraction`, `active_fraction`, `active_registered_fraction`, `comb_loops`, `node_activity` | `node_activity` needs traces (sim) |

## Reference circuits (controls)

`bgm.tasks.references.reference(task, mode)` returns a hand-built genome that solves the task (held-out 1.0 in the
model; `seed_references: true` puts it in the first population). Mode `twoin` with the clamped input at (0, 0):

| Task | Reference | Input sets |
|---|---|---|
| `delay-line` d | path along row 0 and the last column, first d + 1 nodes registered | news, news_own_zero (also onein/zigzag/alt4) |
| `seq-detect` P (len ≤ 7) | register chain on row 0, AND accumulator on row 1 (tap polarity from P), buffers to the far corner | news, news_own_zero |
| `pulse-counter` k ≤ 4 | synchronous counter: staircase of registered XOR stages (own input) with AND carries | news_own_zero |
| `debounce` m = 2 | y' = maj(x(t), x(t−1), y) via state z = y ⊕ x(t−1): z' = ¬z ∧ (x ⊕ x(t−1)), y = z ⊕ x(t−1) | news_own_zero |
| `debounce` m = 3 | y = z ⊕ x(t); d1 = x(t) ⊕ x(t−1), d2 = x(t−1) ⊕ x(t−2); z' = (d1 ∨ d2) ∧ (z ⊕ d1) (16 nodes, no own input) | news, news_own_zero |
| `tone-discrim` T = 2, 4, 8 | c = x(t) ⊕ x(t − T/2) (1 for the target period, 0 for periods dividing T/2, runs of T/2 for longer ones); output = AND of c over the last T/2 + 1 cycles (register chain + registered AND accumulator) | news, news_own_zero |

The user's suite lists no reference for seq-detect 1101/11010, pulse counter 3 at 8×8 or tone-discrim; bgm has
model-verified ones for all of them (hardware check pending). Not yet: debounce m ≥ 4, tone-discrim T = 16 (needs
a larger grid).

**Pulse counter and episodes:** a stream is played after one zero start, so registers cannot be reset between
episodes on hardware. `reset: stream` (default) counts from the start of the stream; `reset: episode` (the user's
suite) resets at every episode and works in the sim backend only (step model).

## Run directory

`config.yaml` (resolved), `config.original.yaml` (the file you ran, comments included), `reproduce.sh` (repeats the
run), `meta.json` (git hash, versions, the exact command), `generations.jsonl`, `evaluations.jsonl` (every genome as
`<bits>:<hex>`, fitness, measures), `validation.jsonl`, `checkpoint.pkl`, `best.json`, `summary.json`.
`runs/` is not in git (decision 18: run data outside git); results worth keeping go to `results/` (below).

## Writing up a run
1. **Before the run**, write its question into the config's `notes:` field ("Does … reach … within …?"). When an
   agent starts a run for you, it first paraphrases your goal and, after you confirm, writes that into `notes:`.
2. **After the run**: `bgm results runs/<date>_<name> results/<date>_<what>` copies the configs, `reproduce.sh`,
   summaries and logs, draws the fitness figure (and the archive map for quality-diversity runs) and writes
   `README.md` following `results/TEMPLATE.md`: the question from `notes:`, setup and numbers from the data. No LLM
   is involved; an existing README is never overwritten without `--force`.
3. **Write the Conclusion** in the README (what it means, what it does not show, what next) and add the printed row
   to `results/README.md`. For a first draft and ideas for follow-on experiments you can give an agent the shared
   prompt [`results/AGENT_PROMPT.md`](../../results/AGENT_PROMPT.md).

Note for scripts that use the `clocked-digital-stream`/`timed-analog-measurement` backends (formerly `stream`/`tone`) directly: the verifier pool starts processes with
`forkserver`, so put the script's work under `if __name__ == "__main__":` (the `bgm` CLI and pytest already do).

## Extending

- **Task:** subclass `bgm.tasks.base.Task`, decorate with `@register_task("name")`, implement `make_episodes(seed,
  split)` (and `score` if not pooled balanced accuracy). Import the module from `bgm/tasks/__init__.py`.
- **Descriptor:** `@register_descriptor("name", (lo, hi), needs=("outs",))` on a function of a `Context`.
- **Mode:** subclass `bgm.modes.base.Mode` (`decode` -> `Phenotype`, `build_template`, `compile` -> (iceconfig,
  netlist)); the generic verifier (`bgm.phenotype.verify.verify_netlist`) checks read-back bitstreams.
