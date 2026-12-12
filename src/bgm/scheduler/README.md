# bgm/scheduler — the run loop

**What it does.** `Runner` is the heart of an experiment. Each generation it asks the algorithm for genomes, gets the
task's training stimulus, has the backend evaluate the genomes, lets the task score the outputs, computes the
behaviour descriptors (quality-diversity runs), and tells the algorithm the results. Around that loop it keeps the
budget (generations, evaluations, hours), checks the best genome on a **held-out** stimulus every few generations
(only held-out results decide "solved"), saves checkpoints so an interrupted run can resume exactly, and writes
everything to the run directory.

**Why it matters.** It is the one place where all plug-ins meet, so every experiment — simulated or on hardware — runs
through the same, tested loop. On hardware it also enforces the safety routine: any unexpected error releases the
boards and runs a health check before the error is reported.

**How it connects.** Built by `bgm run` / `bgm resume` (`cli.py`) from a `RunConfig`; uses `modes`, `tasks`,
`algorithms`, `backends`, `descriptors` through their `get_*` functions and `recorder.Recorder` for files.

```mermaid
flowchart LR
    A["alg.ask()"] --> S["task.stimulus('train')"] --> E["backend.evaluate()"] --> F["task.score_evaluation()"]
    F --> D["descriptors (QD only)"] --> T["alg.tell()"] --> R["record, checkpoint,<br/>held-out check, budget"]
    R -->|"not done"| A
```

| File | What it does |
|---|---|
| `runner.py` | `Runner`: `start(cfg)` (new run) / `resume(run_dir)`, `run()` (the loop until the budget or "solved"), held-out validation, checkpoints, health checks at the end and after any anomaly |
| `__init__.py` | exports `Runner` |
