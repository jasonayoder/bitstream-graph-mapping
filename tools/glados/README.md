# tools/glados — running bgm as a GLaDOS experiment

[GLaDOS](https://automatingsciencepipeline.github.io/Monorepo/) (on the RHIT network) runs parameter sweeps of an
uploaded experiment: every trial gets a config file of parameters, runs in a Kubernetes pod with Python 3.9, and
reports a two-line CSV. bgm needs Python 3.12, IceStorm and its packages, and reaches the boards through iCEFARM on
yatima over the network (`http://yatima.csse.rose-hulman.edu:8080`; bgm rewrites iCEFARM's `localhost` worker
addresses to that host, `worker_url_for` in `bgm.backends.icefarm`). This folder packages bgm for it (WORKLOG item 20).

**Build:** `.venv312/bin/python tools/glados/build_zip.py` → `build/glados/bgm_glados.zip` (≈ 9.5 MB). **Upload** it
as a zip experiment with executable file `glados_main.py`, config format `.ini` (or `.yaml`), result file
`bgm_result.csv` (line 1). **Parameters:** `config` (a file in `configs/`), `board` (one letter per trial — all
trials start at once), `icefarm_url`, `seed`, `wall_hours`, `evaluations`, and any bgm option with dots, e.g.
`algorithm.params.batch_size` (details in the launcher's docstring). The first trial installs uv, Python 3.12 and the
pinned packages into `.bgm/` of the experiment (downloads from PyPI and uv's Python builds; the other trials wait).
Privileged mode is not required: `packages.txt` (`libstdc++6`, for `icepack`) only matters if the runner image lacks it.

**Tested (2026-12-19) with GLaDOS's own runner** (`runner_harness.py`): the runner image of the local GLaDOS
installation (`~/Desktop/GLADOS-Monorepo`, Python 3.9, unprivileged user 10001) unpacked the zip with its checked
extraction, detected a Python experiment, installed the empty requirements, wrote the `.ini` configs and ran the
trials with its own trial loop. A simulation trial and a 3-minute hardware trial on board G (through
`yatima.csse.rose-hulman.edu`, i.e. not `localhost`; 128 circuits, health check passed) both came back `ok` in GLaDOS's
`results.csv`; a broken parameter came back failed. Not yet tested: the first-trial setup (uv, Python 3.12, PyPI
packages — the harness used yatima's Python 3.12 via `BGM_PYTHON` instead of downloading, plus three host libraries
that yatima's Python needs) and the GLaDOS web interface (sign-in needs a Google or GitHub account in a browser).
Fixed on the way: GLaDOS's extraction drops the executable bit (the launcher restores it in every trial), and the
board health check now ships with bgm (`bgm.backends.health`), since the repository's `tools/` are not in the zip.

| File | What |
|---|---|
| `glados_main.py` | the experiment's entry file: setup (once), parameters → `bgm run`, result CSV (Python 3.9, standard library) |
| `build_zip.py` | builds the zip: launcher, bgm source, pinned requirements, configs, board list, IceStorm, bgm cache |
| `configs/sim_example.yaml` | simulation only (no boards): 20 generations of MAP-Elites on the delay line — the first test |
| `runner_harness.py` | runs the zip through GLaDOS's runner code inside its runner image, without the GLaDOS backend (test) |
| `configs/hw_example.yaml` | one board per trial: 3 minutes of random sampling of the slow-oscillator map through iCEFARM on yatima |
