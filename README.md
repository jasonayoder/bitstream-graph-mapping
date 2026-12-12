# bitstream-graph-mapping (bgm)

Evolvable hardware on **Lattice iCE40UP5K** FPGAs, Thompson style: circuits are evolved as graphs that are compiled
**directly to bitstream bits** (no synthesis or place-and-route), and evaluated on real chips — pico2-ice boards
(RP2350B + iCE40UP5K) served by [iCEFARM](https://github.com/evolvablehardware/iCEFARM) — or in a bit-exact simulator
of the same bitstreams. Genome changes therefore become small, predictable bit changes, and evolution is free to exploit
the physics of the chip (combinational loops, clockless oscillators, "logically dead" components that still matter).

- **Tasks:** a digital suite (delay line, sequence detectors, counters, debouncer, digital tone), Thompson's analog tone
  discrimination, input-free variance maximisation, target-frequency oscillators ("pulse count"), free-running
  oscillation for quality diversity.
- **Algorithms:** DEAP-based GAs (microbial, Thompson's GA, …) and pyribs quality diversity (MAP-Elites, CMA-MAE,
  novelty search, DNS).
- **Safety:** every bitstream is verified before it reaches a board (client verifier S4 + firmware interlock S3).

## Quick start (no hardware)
```bash
python3.12 -m venv .venv312 && .venv312/bin/pip install -e ".[dev,plot]"
.venv312/bin/bgm run examples/01_sim_delay_line.yaml        # ~1 min: a GA solves a 2-cycle delay line
.venv312/bin/bgm report --plot runs/<date>_ex01-sim-delay2
```
Needs Python 3.12 and the IceStorm database (`icebox.py`). More, including hardware runs: [`examples/`](examples/README.md).

## Where to look
| | |
|---|---|
| [`STATUS.md`](STATUS.md) | current state, recent results, roadmap |
| [`examples/`](examples/README.md) | four complete runs (two in simulation, two on hardware) |
| [`src/bgm/`](src/bgm) | the package: chip tables, routing, modes, tasks, backends (sim, iCEFARM), algorithms, runner, analysis |
| [`configs/`](configs) | the configurations of the research runs |
| [`tools/`](tools/README.md) | analysis and experiment scripts (ablation, interleaved replication, QD archives, figures) |
| [`docs/`](docs/index.md) | guides, reference, decisions and the numbered research journal (`docs/history/`); `mkdocs serve` |
| [`firmware/`](firmware) | RP2350 firmware sources (tone, stream, pulse count), build scripts, the board health check |
| [`lab/yatima/`](lab/yatima/README.md) | everything about the local lab: host, boards (letters → serials), iCEFARM images, start-up, recovery |
| [`results/`](results/README.md) | kept summaries and figures of runs (full run data in `runs/`, not in git) |
| [`tests/`](tests) | `unit` (fast), `slow` (offline equivalence/verification), `hw` (hardware stages, marker `hw`) |
| [`legacy/`](legacy/README.md) | the original research code (read-only; `bgm` reproduces it bit for bit) |
| [`presentations/`](presentations/README.md) | slide decks and figure scripts |
| [`ctrnn/`](ctrnn/README.md) | separate work: a CTRNN compiler for the iCE40 (self-contained) |

## Contributing
Read [`docs/guide/contributing.md`](docs/guide/contributing.md) first: every folder has a README, every file states
its purpose at the top, every function has a docstring (what and why), and no reference is a bare number or code.
`python tools/repo/readability_check.py` shows what is still missing.

## Tests and CI
```bash
.venv312/bin/python -m pytest tests/unit -q          # ~30 s
.venv312/bin/python -m pytest tests/slow -q          # ~11 min, offline (IceStorm needed)
BGM_HW_SERIAL=<serial> .venv312/bin/python -m pytest -m hw tests/hw -x    # hardware stages (ask first)
```
GitHub Actions ([`.github/workflows/`](.github/workflows)): **ci** — `fast` (ruff check + format, unit tests without
IceStorm) on every push and pull request, `slow` (IceStorm, yosys; bit-for-bit equivalence with the legacy code's frozen
outputs and read-back verification) nightly and on demand (`gh workflow run ci`); **docs** — `mkdocs build --strict` on doc changes, deployed to
GitHub Pages once the repository is public. Hardware tests never run in CI.

## Documentation site
`.venv312/bin/mkdocs serve` builds the site from `docs/` plus the repository pages (STATUS, lab, examples, tools, results,
legacy, presentations; `tools/repo/mkdocs_hooks.py`). On yatima it runs permanently at http://127.0.0.1:8008
([`lab/yatima/bgm-docs.service`](lab/yatima/bgm-docs.service)).

Licence: MIT ([`LICENSE`](LICENSE)).
