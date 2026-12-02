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
`icebox_colbuf`, icebox Python modules in `/usr/local/bin`), yosys, arachne-pnr. Hardware work needs access to the
iCEFARM worker and its `icefarm` client package.
