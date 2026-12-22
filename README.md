# bitstream-graph-mapping (bgm)

Evolvable hardware on **Lattice iCE40UP5K** FPGAs, Thompson style: circuits are evolved as graphs that are compiled
**directly to bitstream bits** (no synthesis or place-and-route), and evaluated on real chips — pico2-ice boards
(RP2350B + iCE40UP5K) served by [iCEFARM](https://github.com/evolvablehardware/iCEFARM) — or in a bit-exact simulator
of the same bitstreams ([documentation site](https://jasonayoder.github.io/bitstream-graph-mapping/)). Genome changes therefore become small, predictable bit changes, and evolution is free to exploit
the physics of the chip (combinational loops, clockless oscillators, "logically dead" components that still matter).

> **New here, or a student?** Start with the **learning pages**: short illustrated explanations of the ideas behind
> this project, from what an FPGA is to Thompson's experiments, fabric modes, tasks, fitness and quality diversity.
> Read them online at **https://jasonayoder.github.io/bitstream-graph-mapping/learn/** (or in the repository:
> [`docs/learn/`](docs/learn/index.md)).

- **Tasks:** a digital suite (delay line, sequence detectors, counters, debouncer, digital tone), Thompson's analog tone
  discrimination, input-free variance maximisation, target-frequency oscillators ("pulse count"), free-running
  oscillation for quality diversity.
- **Algorithms:** DEAP-based GAs (microbial, Thompson's GA, …) and pyribs quality diversity (MAP-Elites, CMA-MAE,
  novelty search, DNS).
- **Safety:** every bitstream is verified before it reaches a board: no design may drive the two FPGA pins the
  microcontroller drives (bgm's client verifier on the PC, rule S4, and the firmware interlock on the board, rule S3).

## Quick start (no hardware)
```bash
python3.12 -m venv .venv && source .venv/bin/activate     # Python 3.12; activate in every new terminal
pip install -e ".[dev,plot]"                              # or: pip install -r requirements.txt (the lab's exact versions)
bgm run examples/01_sim_delay_line.yaml                   # ~1 min: a GA solves a 2-cycle delay line
bgm report --plot runs/<date>_ex01-sim-delay2
```
Simulation needs nothing else. Building bitstreams (hardware runs, slow tests) also needs Project IceStorm; hardware
runs need an iCEFARM server with boards. Full installation guide: [`docs/guide/getting-started.md`](docs/guide/getting-started.md);
worked examples, including hardware runs: [`examples/`](examples/README.md).

## Where to look
| | |
|---|---|
| [`STATUS.md`](STATUS.md) | current state, recent results, roadmap |
| [`examples/`](examples/README.md) | four complete runs (two in simulation, two on hardware) |
| [`src/bgm/`](src/bgm) | the package: chip tables, routing, modes, tasks, backends (sim, iCEFARM), algorithms, runner, analysis |
| [`configs/`](configs) | the configurations of the research runs |
| [`tools/`](tools/README.md) | analysis and experiment scripts (ablation, interleaved replication, QD archives, figures) |
| [`docs/`](docs/index.md) | guides, reference, decisions and the numbered research journal (`docs/history/`); `mkdocs serve` |
| [`firmware/`](firmware/README.md) | RP2350 firmware: timed-analog-measurement, clocked-digital-stream, edge-counter-10ch, upstream-pulse-count; build and reproducibility scripts |
| [`lab/yatima/`](lab/yatima/README.md) | everything about the local lab: host, boards (letters → serials), iCEFARM images, start-up, recovery |
| [`results/`](results/README.md) | kept summaries and figures of runs (full run data in `runs/`, not in git) |
| [`tests/`](tests) | `unit` (fast), `slow` (offline equivalence/verification), `hw` (hardware stages, marker `hw`) |
| `legacy/` (archived) | the original research code, removed from `main` on 2026-12-14 and kept on the branch `archive/legacy`, tag [`legacy-final`](https://github.com/jasonayoder/bitstream-graph-mapping/tree/legacy-final/legacy); `bgm` reproduces it bit for bit |
| [`presentations/`](presentations/README.md) | slide decks and figure scripts |
| [`timing/`](timing/README.md) | how long a hardware evaluation takes, stage by stage: the timing test and its recorded data |
| [`ctrnn/`](ctrnn/README.md) | separate work: a CTRNN compiler for the iCE40 (self-contained) |
| [`pulse_decay/`](pulse_decay/README.md) | separate experiment: does a pulse circulating in unclocked logic run down? (Phase 0 of the mortal-computing project; Verilog + Yosys/nextpnr) |

## Contributing
Read [`docs/guide/contributing.md`](docs/guide/contributing.md) first: every folder has a README, every file states
its purpose at the top, every function has a docstring (what and why), and no reference is a bare number or code.
`python tools/repo/readability_check.py` shows what is still missing.

## Tests and CI
```bash
pytest -m "not slow and not hw" -q          # fast tests, ~30 s
pytest -m slow -q tests/slow                # ~11 min, offline (IceStorm needed)
BGM_HW_SERIAL=<serial> pytest -m hw tests/hw -x    # hardware stages (ask first)
```
GitHub Actions ([`.github/workflows/`](.github/workflows)): **ci** — `fast` (ruff check + format, unit tests without
IceStorm) on every push and pull request, `slow` (IceStorm, yosys; bit-for-bit equivalence with the legacy code's frozen
outputs and read-back verification) nightly and on demand (`gh workflow run ci`); **docs** — `mkdocs build --strict` on doc changes, deployed to
GitHub Pages (the docs site below). Hardware tests never run in CI.

## Documentation site
**Online: https://jasonayoder.github.io/bitstream-graph-mapping/** (rebuilt from `main` by the `docs` workflow on every
push that changes the docs). Locally, `mkdocs serve` (extra `docs`) builds the site from `docs/` plus the repository pages (STATUS, lab, examples, tools, results,
presentations, timing; `tools/repo/mkdocs_hooks.py`). On yatima it runs permanently at http://127.0.0.1:8008
([`lab/yatima/bgm-docs.service`](lab/yatima/bgm-docs.service)).

Licence: MIT ([`LICENSE`](LICENSE)).
