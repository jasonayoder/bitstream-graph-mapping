# bgm/config — the experiment file: YAML in, validated settings out

**What it does.** An experiment is described by one YAML file (examples in `configs/` and `examples/`; every option is
explained in [`configs/README.md`](../../../configs/README.md)). This package reads that file, applies command-line
overrides (`--set budget.wall_hours=2`), checks every value and every combination (for example: a quality-diversity
algorithm needs descriptors; a clockless run needs a task without input), and returns a `RunConfig` object the rest of
bgm reads its settings from.

**Why it matters.** A typo or an impossible combination should fail *before* an hour of board time is spent, with a
message that says what is wrong. The resolved configuration is saved in every run directory, so a run can always be
repeated exactly (`bgm resume` reloads it from there).

**How it connects.** `bgm run` → `load_config` → `RunConfig` → `scheduler.Runner`, which builds the mode, task,
algorithm and backend named in it through their registries.

| File | What it does |
|---|---|
| `schema.py` | the settings as pydantic models (`RunConfig` with `Component` for mode/task/algorithm/backend, `Budget`, `Boards`, `Recorder`, `Oscillation`), `load_config` (YAML + overrides + checks), `dump_config` (what the run directory stores); also translates former backend names (`tone`, `stream`) to the current ones |
| `lab.py` | board letters → serial numbers, from `lab/<lab>/boards.yaml` (the only place serials are written down), so configs can say `serials: [I]` |
| `__init__.py` | exports `load_config`, `RunConfig`, `dump_config` |
