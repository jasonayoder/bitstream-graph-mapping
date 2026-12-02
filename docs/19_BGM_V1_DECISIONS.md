# bgm v1 — decision record and restructure plan (2026-12-02)

The user's decisions for the fresh modular system (asked one at a time, recommended option first). This record is
authoritative for the implementation; it will move to `docs/decisions/0001-bgm-v1.md` in the new docs structure.

| # | Topic | Decision |
|---|---|---|
| 1 | Repository layout | **Same repo: new installable package in `src/bgm/` + `legacy/`** for the current scripts (moved unchanged, still runnable); good parts ported into the package |
| 2 | Package / CLI name | **`bgm`** (`import bgm`, `bgm run config.yaml`) |
| 3 | Config format | **YAML + pydantic** validation; base + overrides; resolved config saved with every run |
| 4 | Genome representation | **Compact bit-string genomes per mode + a common phenotype layer** (cells/nodes, inputs, function, register, IO) used by the shared compiler, models, tracer, descriptors, reports |
| 5 | v1 fabric modes | **All**: 2-input fabric, Thompson cell, 4-input zigzag, 1-input, 4-input alternating |
| 6 | Own/0 node inputs | **Yes, configurable** (inputs {N,E,S,W,own,0} vs N/E/S/W) — needs routing check + tests |
| 7 | Output placement | **Both, configurable**: fixed tile or the user's 8-bit Gray-coded pin gene (precomputed, verified route per tile to pin 27) |
| 8 | v1 tasks | **Digital suite** (delay line, seq-detect 10/101/1101/11010, pulse counter, debouncer, digital tone) + **analog tone task** + **Task plugin API** for the user's new behaviours |
| 9 | Start state | **Zero start now** (episodes back to back, warm-up unscored); config designed so the s_r start-state panel can be added later |
| 10 | Pulse counter | **Pin-only scoring on hardware**; the user's joint score available on the sim backend |
| 11 | Algorithms | **DEAP GA family** (Thompson GA, (μ+λ), (1+λ), tournament, the suite's microbial ring GA) **+ pyribs QD** (MAP-Elites, CMA-MAE soft archive, novelty/DNS archives) via the tested connector, common ask/tell interface |
| 12 | QD descriptors | **Registry + config** (toggle rate, duty, registered fraction, active cells, loops, latency, per-period means, …; declared ranges; tasks can add their own) |
| 13 | Multi-board | **Both, configurable**: board pool (one population) or one population per board; elite re-test on other boards later |
| 14 | Scheduling | **Batch-synchronous default; optional asynchronous/steady-state for QD** over a board pool |
| 15 | Analog tone fitness default | **Noise-aware** (difference − 2·SE) **+ settle window + counterbalanced sequences**; raw/calibrated always logged |
| 16 | Simulation | **Verification + full `sim` backend** (CI, algorithm development, reality-gap logging per elite); no pre-screening on hardware runs |
| 17 | Firmware scope | **Keep tone + stream; add RP2350 temperature; add multi-output stream** (several FPGA pins sampled per cycle) |
| 18 | Run data | **`runs/<date>_<name>/` outside git** (resolved config, git hash, boards, every evaluation, checkpoints, archives, best bitstreams); selected summaries committed to `results/` |
| 19 | Engineering | **pytest with fast/slow/hw marks; GitHub Actions CI; ruff + type hints; pyproject with pinned deps (Python 3.12)** |
| 20 | Docs | **mkdocs site now** (guide / reference / history / decisions) |
| 21 | Licence | **MIT** |
| 22 | Live runs | **r2c, r2n, d8a keep running**; their code moves to `legacy/` only at a clean, chunk-boundary restart that points the runners at the new paths |
| 23 | Autonomy | **Full autonomy incl. firmware** (build, verify, deploy firmware states and iCEFARM images following the safety procedure; stop at the first unexpected result) |
| 24 | Boards / publishing | **bgm may use board C + the four unused boards** (34F650D6EEA51406, 800CE6BD9F87C6F5, B6E59229BFBEB098, BD034A15C6F8EA5C; A/B/D stay with r2c/r2n/d8a); **publish the mkdocs site to GitHub Pages**; **push to `main` as work progresses** |

## Target repository layout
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

## Milestones (each ends with tests passing, docs updated, commit + push)
M1 skeleton: pyproject, package layout, MIT licence, ruff, pytest marks, CI, mkdocs + Pages; docs restructured.
M2 chip/route/phenotype core ported from the proven code (+ net tracer) with tests reproducing current checks.
M3 modes: 2-input (own/0 option, pin gene), Thompson cell; then zigzag, 1-input, alternating (with offline checks).
M4 tasks: digital suite + analog tone + plugin API; models/sim backend; reference circuits as controls.
M5 algorithms (DEAP GA family, pyribs QD) + scheduler (pool/per-board, sync/async) + recorder + CLI.
M6 backends: iCEFARM tone/stream; hardware test stages per mode on free boards.
M7 firmware: temperature + multi-output stream (build, safety checks, image, deploy, hardware tests).
M8 legacy move at a chunk-boundary restart of r2c/r2n/d8a; reproduce one legacy result on bgm; release notes.
