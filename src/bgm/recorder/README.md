# bgm/recorder — run directories, checkpoints and reports

**What it does.** Every run gets its own folder `runs/<date>_<name>/` (outside git) holding everything needed to
understand and repeat it:

| File in the run directory | Content |
|---|---|
| `config.yaml` | the resolved configuration (after `--set` overrides) |
| `meta.json` | git commit, library versions, start time |
| `generations.jsonl` | one line per generation: best/median fitness, archive statistics, elapsed time |
| `evaluations.jsonl` | one line per evaluation: genome (hex), fitness, descriptors, task metrics, backend info |
| `validation.jsonl` | held-out checks of the best genome |
| `checkpoint.pkl` | the complete algorithm state, for `bgm resume` |
| `best.json`, `summary.json` | the best genome and the final summary |
| `health.jsonl` | board health checks (hardware runs) |

**Why it matters.** Results are only worth something if they can be traced back to an exact configuration, code
version and genome; checkpoints protect long hardware runs from interruptions.

**How it connects.** `scheduler.Runner` creates the `Recorder` and appends to it every generation; `bgm report RUN_DIR`
reads it back.

| File | What it does |
|---|---|
| `run.py` | `Recorder` (create a run directory, append JSON lines, write JSON files, save/load checkpoints) and the genome ↔ hex helpers |
| `report.py` | `bgm report`: a text summary of a run directory and an optional fitness plot |
| `__init__.py` | exports `Recorder`, `genome_hex`, `hex_genome` |
