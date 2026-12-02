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
├── icefarm/           overlay states, Dockerfiles, compose files, APPLY.md (from patches/)
├── docs/              guide/, reference/, history/ (current 00–18 + logs), decisions/
├── results/           selected run summaries (small)
├── runs/              (git-ignored) run directories
└── legacy/            the current scripts (graph_asc.py, tone/*, grid_study.py, …), unchanged
```
