# Getting started: installation and first steps

This page sets up bgm on your own computer. What you need depends on what you want to do:

| You want to … | You need |
|---|---|
| run simulations, develop algorithms or tasks, run the fast tests | Python 3.12 and the `bgm` package — nothing else |
| build bitstreams, run the slow tests (read-back verification) | + Project IceStorm (and yosys for one slow test) |
| run experiments on real pico2-ice boards | + an iCEFARM server with boards and the `icefarm` client package |

Everything that is specific to our lab computer (yatima: its boards, its iCEFARM images, start-up and recovery) is in
[`lab/yatima/`](../../lab/yatima/README.md), not here.

## 1. Python and a virtual environment
bgm needs **Python 3.12** (`requires-python = ">=3.12,<3.13"` in `pyproject.toml`; the pinned numerical libraries
are tested with 3.12 only). Check with `python3.12 --version`; on Ubuntu, `sudo apt install python3.12 python3.12-venv`
(or use [pyenv](https://github.com/pyenv/pyenv) / [uv](https://docs.astral.sh/uv/)).

Work inside a **virtual environment** (a private folder of packages for this project), so bgm's pinned library
versions never clash with other projects:
```bash
git clone https://github.com/jasonayoder/bitstream-graph-mapping && cd bitstream-graph-mapping
python3.12 -m venv .venv            # create it once (any folder name works; the lab uses .venv312)
source .venv/bin/activate           # every new terminal: activate it (Windows: .venv\Scripts\activate)
```
All commands in this documentation assume an activated environment, so `python`, `pip`, `bgm` and `pytest` are the
project's own. (Without activating, call them by path: `.venv/bin/bgm …`.)

## 2. Install bgm
bgm is installed in *editable* mode (`-e`): Python uses the files in `src/` directly, so your changes take effect
without reinstalling. The core install covers simulation; optional **extras** add the rest:

| Extra | Adds | Needed for |
|---|---|---|
| (none) | numpy, DEAP, pyribs, pydantic, PyYAML | everything in simulation |
| `dev` | pytest, ruff | running the tests, the lint checks before a commit |
| `plot` | matplotlib | `bgm report --plot` and the analysis figures |
| `docs` | mkdocs-material | building this documentation site |
| `hw` | the `icefarm` client | hardware runs |

```bash
pip install -e ".[dev,plot]"         # typical for simulation and development
pip install -e ".[dev,plot,docs,hw]" # everything
```
For **exactly** the versions our lab uses (a reproducible environment, all extras included):
`pip install -r requirements.txt`.

## 3. Check the installation
```bash
bgm info                                   # library versions; "icebox found" or "NOT found" (fine for simulation)
pytest -m "not slow and not hw" -q         # fast tests, ~30 s: all pass (a few skip without IceStorm)
bgm run examples/01_sim_delay_line.yaml    # ~1 min: a GA evolves a 2-cycle delay line in simulation
bgm report --plot runs/<date>_ex01-sim-delay2     # summary and fitness.png of that run
```
Runs are written to `runs/<date>_<name>/` (not in git). The worked examples, two in simulation and two on hardware,
are explained in [`examples/`](../../examples/README.md); every config option in
[`configs/README.md`](../../configs/README.md).

## 4. Optional: IceStorm, for bitstreams and the slow tests
[Project IceStorm](https://github.com/YosysHQ/icestorm) documents the iCE40 bitstream format. bgm uses its Python
module `icebox` (the chip database) and its tools `icepack`, `iceunpack`, `icebox_vlog` and `icebox_colbuf`. It is not
needed for simulation (decoding genomes, the models, tasks, algorithms and the `sim` backend work without it), but it
is needed to build bitstreams and therefore for hardware runs and the slow tests. bgm does **not** need a
place-and-route tool (the IO settings ship with the package).

- **From source** (what the lab uses; installs `icebox.py` and the tools into `/usr/local/bin`, where bgm looks by
  default): `git clone https://github.com/YosysHQ/icestorm && cd icestorm && make -j4 && sudo make install`
  (needs a C++ compiler, `pkg-config`, `python3` and the libraries listed in IceStorm's README).
- **From the Ubuntu packages**: `sudo apt install fpga-icestorm fpga-icestorm-chipdb`; the Python modules are then
  elsewhere, so tell bgm where: `export BGM_ICEBOX_PATH=$(dirname "$(dpkg -L fpga-icestorm | grep -m1 '/icebox.py$')")`
  (this is what CI does; the packaged version is older than the lab's source build).
- **yosys** (`sudo apt install yosys`) is needed only by one slow test, which simulates a bitstream as Verilog.

Check: `bgm info` reports `icebox found`; then `pytest -m slow -q tests/slow` (about 10 minutes) verifies the
bitstreams of every mode and their bit-for-bit agreement with the hardware-proven research code.

## 5. Optional: hardware
Hardware runs talk to pico2-ice boards only through an **iCEFARM** server (never directly over USB) and need the
client package (`pip install -e ".[hw]"`). The boards also need our firmware, which the iCEFARM worker flashes
([`firmware/`](../../firmware/README.md)). Before any hardware work, read the binding safety rules in
[operations](operations.md); our lab's server, boards and start-up procedure are documented in
[`lab/yatima/`](../../lab/yatima/README.md). Boards are named by letter in configs; another lab supplies its own
`lab/<name>/boards.yaml` and sets `BGM_LAB=<name>` (or `BGM_BOARDS=<path to boards.yaml>`).

## Settings (environment variables)
| Variable | Default | What it does |
|---|---|---|
| `BGM_ICEBOX_PATH` | `/usr/local/bin` | folder containing IceStorm's `icebox.py` |
| `BGM_CACHE` | `~/.cache/bgm` | cache of the routing graph and the mode templates (delete it to rebuild) |
| `BGM_LAB` / `BGM_BOARDS` | `yatima` / — | which lab's board list (`lab/<lab>/boards.yaml`) maps board letters to serials |
| `BGM_HW_SERIAL` | — | the board the hardware tests use (`tests/hw/README.md`) |

## Troubleshooting
- **`ModuleNotFoundError: bgm`** — the virtual environment is not activated (or bgm was installed into another one).
- **`icebox (Project IceStorm) not found`** — you started something that builds bitstreams; install IceStorm or set
  `BGM_ICEBOX_PATH` (section 4). Simulation does not need it.
- **pip refuses to install (Python version)** — bgm requires Python 3.12; create the environment with `python3.12`.
- **The first hardware or slow-test run is slow** — the routing graph and the mode's template are computed once and
  then cached in `~/.cache/bgm`.
