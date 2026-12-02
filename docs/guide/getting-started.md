# Getting started

```bash
cd ~/Desktop/bitstream-mapping-claude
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
([startup](icefarm-startup.md)) and its `icefarm` client package (installed in `.venv312`).

First steps with bgm:
```bash
.venv312/bin/bgm list                                                    # what is registered
.venv312/bin/bgm run configs/delay8_fabric8_sim_mapelites.yaml --set budget.generations=20
.venv312/bin/bgm report runs/<date>_delay8-fabric8-sim-me --plot
```
Templates are cached in `~/.cache/bgm/templates` (delete to rebuild; `BGM_CACHE` moves the cache).
