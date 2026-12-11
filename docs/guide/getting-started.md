# Getting started

```bash
git clone https://github.com/jasonayoder/bitstream-graph-mapping-claude && cd bitstream-graph-mapping-claude
python3.12 -m venv .venv312 && .venv312/bin/pip install -e ".[dev,docs,plot]"
.venv312/bin/bgm info                      # versions
.venv312/bin/pytest -m "not slow and not hw"   # fast tests
.venv312/bin/pytest -m slow                # offline checks (need IceStorm + yosys on PATH)
.venv312/bin/mkdocs serve                  # this documentation locally
```
Requirements for slow tests and bitstream work: Project IceStorm (`icepack`, `iceunpack`, `icebox_vlog`,
`icebox_colbuf`, icebox Python modules in `/usr/local/bin`, or set `BGM_ICEBOX_PATH`) and yosys. bgm does not need
arachne-pnr (the IO settings are package data); some legacy scripts do. Decoding, models, tasks, algorithms and
the sim backend work without IceStorm (the fast tests run anywhere). Hardware work needs the iCEFARM stack
(local set-up: [`lab/yatima/`](../../lab/yatima/README.md)) and its `icefarm` client package (installed in `.venv312`).

First steps with bgm: the worked examples in [`examples/`](../../examples/README.md) (two in simulation, two on hardware).
```bash
.venv312/bin/bgm list                                         # what is registered
.venv312/bin/bgm run examples/01_sim_delay_line.yaml          # ~1 min, solves
.venv312/bin/bgm report --plot runs/<date>_ex01-sim-delay2
```
Templates are cached in `~/.cache/bgm/templates` (delete to rebuild; `BGM_CACHE` moves the cache).
