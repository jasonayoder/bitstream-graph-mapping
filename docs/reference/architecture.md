# Architecture (bgm v1)

Layers (each a plug-in point; details in [decisions/0001](../decisions/0001-bgm-v1.md) and the history design
draft [16](../history/16_MODULAR_SYSTEM_DESIGN.md)):

| Layer | Package | Responsibility |
|---|---|---|
| Config | `bgm.config` | YAML + pydantic experiment description, validation |
| Chip | `bgm.chip` | iCE40UP5K tables, regions, pins, interlock rules |
| Routing | `bgm.route` | local/span routing, IO routes, net tracer |
| Modes | `bgm.modes` | fabric layouts and genome codecs |
| Phenotype | `bgm.phenotype` | common circuit description, compiler to .asc/.bin |
| Models | `bgm.models` | software simulation, pin-level harness |
| Tasks | `bgm.tasks` | stimuli, targets, scoring, held-out validation |
| Descriptors | `bgm.descriptors` | QD behaviour descriptors |
| Algorithms | `bgm.algorithms` | DEAP GA family, pyribs QD, ask/tell |
| Backends | `bgm.backends` | sim, iCEFARM tone/stream |
| Scheduler | `bgm.scheduler` | boards, batching, health checks |
| Recorder | `bgm.recorder` | runs/, logs, checkpoints, reports |

## Repository layout
```
bitstream-graph-mapping-claude/
├── pyproject.toml, LICENSE (MIT), README.md, mkdocs.yml, .github/workflows/ (ci.yml, docs.yml)
├── src/bgm/
│   ├── config/        pydantic models, YAML loading, overrides, validation of combinations
│   ├── chip/          iCE40UP5K tables (tracks, pins, tiles, regions), icebox access, pin map, interlock rules
│   ├── route/         local routing, span routing (PathFinder), IO routes, net tracer
│   ├── modes/         one module per fabric mode: layout, genome codec, phenotype decode, templates
│   ├── phenotype/     common phenotype model, compiler phenotype → .asc/.bin, decompile/verification
│   ├── models/        Step()/cell simulators (sim backend), pin-level simulation harness
│   ├── tasks/         task plugin API + digital suite + analog tone (stimuli, targets, scoring, held-out)
│   ├── descriptors/   descriptor registry
│   ├── algorithms/    ask/tell interface, DEAP GA family, pyribs QD connector
│   ├── backends/      sim backend, iCEFARM backend (tone/stream clients, reservations, safety verifier)
│   ├── scheduler/     board pools, batching, async QD, health checks, anomaly policy
│   ├── recorder/      run directories, logs, checkpoints, archives, reports/plots
│   └── cli.py         `bgm run|verify|hwtest|report|healthcheck`
├── configs/           example and experiment YAMLs (one per task × mode × algorithm)
├── tests/             unit (fast), offline checks (slow), hardware (hw)
├── firmware/          tone_fw, stream_fw (+ new temperature / multi-output variants), build + safety-check scripts
├── icefarm/           overlay states, Dockerfiles, compose files, APPLY.md (from patches/; since 2026-12-11 in lab/yatima/icefarm/)
├── docs/              guide/, reference/, history/ (current 00–18 + logs), decisions/
├── results/           selected run summaries (small)
├── runs/              (git-ignored) run directories
└── legacy/            the current scripts (graph_asc.py, tone/*, grid_study.py, …), unchanged
```

## Implementation status and data flow (2026-12-02)

```
config (YAML) ──► Runner ──ask──► Algorithm (DEAP GA family | pyribs QD)
                    │                 ▲ tell(fitness, measures)
                    ▼                 │
          Task.stimulus(split, seed, generation)          Descriptors(Context)
                    │                                       ▲
                    ▼                                       │
  Backend.evaluate(genomes, stimulus) ──► Evaluation(outs | segments, trace?) ──► Task.score_evaluation
     sim:    Mode.decode → Phenotype → models.fast (output cone, compiled) / models.step (traces)
     stream/tone: Mode.compile(template) → pack.write_bin → interlock.verify_file (S3+S4) → iCEFARM → parse
```

| Module | Content | Tested against |
|---|---|---|
| `chip.env`, `chip.tables`, `chip.template`, `chip.interlock` | icebox access (optional import), chip tables, IO template (package data, no arachne-pnr), output-pin IO bits, S3/S4 | legacy tables, template, interlock verdicts |
| `route.nets`, `route.pins`, `route.pathfinder`, `route.local`, `route.tracer` | routing graph, collateral-free pin routes, deterministic PathFinder, local track solver, active-switch tracer | legacy routes/tracer; hash-seed independence |
| `phenotype.model`, `phenotype.verify`, `phenotype.pack`, `phenotype.probe` | nodes with truth tables over sources (node/input/const); read-back verifier of compile netlists; .asc/.bin/colbuf; stream2 probe | every mode variant read back |
| `models.step`, `models.fast` | Step() (settle, edge, settle; topological for loop-free cones; Gauss-Seidel otherwise), compiled cone model | each other; legacy fabric/cell models |
| `modes.twoin`, `modes.thompson`, `modes.lutgrid` (`onein`, `zigzag`, `alt4`) | layouts, codecs, templates (cached in `~/.cache/bgm/templates`), compile | legacy templates bit for bit (twoin fabric8, thompson) |
| `tasks.digital`, `tasks.tone_analog`, `tasks.references` | the user's suite, Thompson's tone task (noise-aware), reference circuits | targets, masks, fitness properties |
| `algorithms.ga`, `algorithms.qd` | thompson_ga, mu_plus_lambda, one_plus_lambda, tournament_ga, microbial; map_elites, cma_mae, novelty, dns | OneMax, determinism, archives |
| `backends.sim`, `backends.icefarm` | sim; stream (incl. stream2 `outs=`) and tone over iCEFARM, round robin, SafetyError | fake iCEFARM client |
| `scheduler.runner`, `recorder.run`, `config.schema`, `cli` | run loop, checkpoints/resume, health checks, run directories, YAML validation, CLI | end-to-end sim runs, resume equality |
