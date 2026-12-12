# Examples: running evolution with bgm

Four small, complete runs. Examples 1–2 need no hardware (they run anywhere `bgm` is installed); 3–4 use one pico2-ice
board through iCEFARM. All commands run from the repository root with the project venv (`.venv312/bin/...`, or
`bgm`/`python` after `source .venv312/bin/activate`).

| # | Config | Hardware | Time | What it shows |
|---|---|---|---|---|
| 1 | [`01_sim_delay_line.yaml`](01_sim_delay_line.yaml) | no | ~1 min | a GA (microbial) solving a 2-cycle delay line; held-out 1.0 |
| 2 | [`02_sim_map_elites.yaml`](02_sim_map_elites.yaml) | no | ~2 min | MAP-Elites (pyribs) with behaviour descriptors on the falling-edge detector |
| 3 | [`03_hw_pulsecount.yaml`](03_hw_pulsecount.yaml) | 1 board | ~20–45 min | a free-running, clockless oscillator evolved to a target frequency (10 MHz) |
| 4 | [`04_hw_oscillation_qd.yaml`](04_hw_oscillation_qd.yaml) | 1 board | ~15 min | MAP-Elites over oscillators: frequency × circuit size, objective = consistency |

## 0. Install and check
```bash
python3.12 -m venv .venv312 && .venv312/bin/pip install -e ".[dev]"   # once (the lab venv already has it)
.venv312/bin/bgm info            # versions; IceStorm tools found?
.venv312/bin/bgm list            # registered modes, tasks, algorithms, backends, descriptors
.venv312/bin/bgm validate examples/01_sim_delay_line.yaml
```
The IceStorm database (`icebox.py`, `/usr/local/bin` here) is needed to compile genomes to bitstreams.

## 1. A simulated run
```bash
.venv312/bin/bgm run examples/01_sim_delay_line.yaml
.venv312/bin/bgm report --plot runs/<date>_ex01-sim-delay2        # summary + fitness.png
```
Expected: `held-out 1.0000 SOLVED` after roughly 16,000 evaluations. Every run writes a directory under `runs/`
(not in git): the resolved `config.yaml`, `generations.jsonl`, `evaluations.jsonl` (every genome + fitness),
`validation.jsonl`, `best.json`, `checkpoint.pkl` (`bgm resume <run dir>` continues it), `summary.json`.
Change anything from the command line: `--set seed=7`, `--set 'task.params={d: 8}'`, `--set algorithm.params.pop=64`.

## 2. Quality diversity in simulation
```bash
.venv312/bin/bgm run examples/02_sim_map_elites.yaml
.venv312/bin/bgm report --plot runs/<date>_ex02-sim-seq10-me     # elites, QD score, held-out of the best elite
```
The archive keeps the best genome per behaviour cell (registered fraction × output toggle rate). On these digital tasks
QD fills an archive but does not beat the GA (journal 21); it pays off when the behaviour space itself is the question
(example 4).

## 3. Hardware: a target-frequency oscillator
Ask before using boards (lab rules: [`lab/yatima/README.md`](../lab/yatima/README.md)). Boards are named by letter
(`lab/yatima/boards.yaml`); pick a free one:
```bash
docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select id, device_status from device order by id;"
.venv312/bin/bgm run examples/03_hw_pulsecount.yaml --set 'boards.serials=["F"]'
```
Each evaluation loads one bitstream, waits 100 ms, counts the output edges in 5 × 200 ms hardware-timed windows and
scores the worst window's distance to 10 MHz. Solved = held-out (10 × 500 ms) within 3 %. A run ends with a board health
check. Warm start from an earlier run: `--set 'seed_genomes=["runs/<run dir>"]' --set seed_mutants=31` (journal 26).

## 4. Hardware: MAP-Elites over oscillators
```bash
.venv312/bin/bgm run examples/04_hw_oscillation_qd.yaml --set 'boards.serials=["F"]'
.venv312/bin/python tools/analysis/plot_qd_archive.py runs/<date>_ex04-hw-oscillation-qd archive.png
```
The full experiment (10,000 evaluations, warm start from earlier runs, ~8 h) is
[`configs/hw_oscillation_me_fabric8_noinput_clockless.yaml`](../configs/hw_oscillation_me_fabric8_noinput_clockless.yaml);
re-measure its elites afterwards with `tools/studies/validate_archive.py` (journal 26).

## Next steps
- Analyse an evolved circuit: draw it (`tools/analysis/plot_twoin_circuit.py`), knock out its parts (`tools/studies/ablation.py auto`,
  `tools/studies/interleaved.py`), compare boards — see [`tools/README.md`](../tools/README.md).
- All configuration keys: [`docs/guide/using-bgm.md`](../docs/guide/using-bgm.md); package layout:
  [`docs/reference/architecture.md`](../docs/reference/architecture.md); research configs: [`configs/`](../configs/); **every config option is explained in [`configs/README.md`](../configs/README.md)**.
- Add a task or descriptor: `@register_task` / `@register_descriptor` (using-bgm, "Extending").
