# (History) START HERE as of 2026-12-01

> Superseded by [docs/index.md](../index.md) (2026-12-02). Kept unchanged below as a record; paths such as
> `docs/09` now mean `docs/history/09_…`.

# START HERE: iCE40UP5K graph → bitstream project

Project folder: `~/Desktop/bitstream-mapping-claude/` (all paths below are relative to it).
**Last updated: 2026-12-01.** A new chat should read this page first, then the docs it points to.

## Goal
Evolvable-hardware research on Lattice iCE40UP5K FPGAs (pico2-ice boards, 8 on an iCEFARM worker).
Circuits are compiled **directly to bitstream bits** (no yosys/nextpnr), so genome changes become small,
predictable bit changes. Two task families: **Thompson-style tone discrimination** (1 kHz vs 10 kHz,
analogue-ish readout) and the user's **digital task suite** (delay line, sequence detectors, counters,
debouncer, digital tone; balanced accuracy, cycle-synchronous). Longer term: a configuration-driven
modular system (docs/16) with DEAP and quality-diversity algorithms.

## Where things stand (2026-12-01)
- **Compiler foundations** (`graph_asc.py`, `span_route.py`, `tone/designs.py`): graph → .asc → .bin, local
  + span routing, any of the 10 RP2350-shared pins; verified offline (full fabric) and on hardware (`06`).
- **Grid modes** (`13`): routability of 1-input, 2-input, 4-input alternating/zigzag (zigzag chosen over
  skewed), Thompson cell; regions center/full, folded torus, RAM-column span crossings (chip tables).
- **Thompson-cell mode** (`14`): built, verified, hardware controls PASS. Run r1 (raw fitness): selection
  followed readout noise. **Continuous runs since 2026-11-30 20:37:** r2c clocked on board A, r2n clockless
  on board B, calibrated fitness, `tone/continuous.sh`, 6-hourly check-ins with diversity metrics
  (`tone/diversity.py`). r2c rose to ~0.17 (best 0.39) but its top genomes do **not** discriminate on board C
  and not on board A either (sign-random, large variance): noise selection, not discrimination; both populations converged by gen ~40.
- **Mode 1, 2-input full fabric** (`15`): built, verified offline, **hardware H0–H5 PASS on board C**.
- **Digital task pilot** (`17`): delay line d = 8 on an 8×8 fabric, new **`stream` firmware** (stepped clock,
  bit per cycle, zero start). Worker image **`bmc/icefarm:v2-tone5-stream1` applied 2026-12-01**; hardware
  stages S0–S5 all PASS on board D (bit-for-bit = model; reference delay line BA 1.0); **evolution run d8a
  running on board D since 21:59** (`tone/continuous_fabric.sh`).
- **Modular system → `bgm` v1**: all decisions made 2026-12-02 (`19`); implementation in milestones M1–M8 (full autonomy).
- **Readout/analogue**: dithered digital readout default (`12`); integrator parts + solderless options and
  multi-circuit ADC map in `09` §11.1b/§11.5 (site visit).
- **Git**: repository created 2026-12-01, pushed to `github.com/jasonayoder/bitstream-graph-mapping-claude` (see "Repository").

## Boards (serials) and what they do
| Board | Serial | Use |
|---|---|---|
| A | C47D0549D1C3DCA2 | r2c (Thompson cell, clocked), continuous |
| B | EFB54F1CAC02552B | r2n (Thompson cell, clockless), continuous |
| C | 0DD72323B12CBB01 | mode-1 hardware tests, r2c re-test; free |
| D | 776AD2A4E188A95A | d8a (digital delay line, `stream`), continuous |

Unused so far: 34F650D6EEA51406, 800CE6BD9F87C6F5, B6E59229BFBEB098, BD034A15C6F8EA5C (unused).

## Repository
Git repo in this folder, remote `origin` = https://github.com/jasonayoder/bitstream-graph-mapping-claude.git
(branch `main`; push via the gh credential helper: `git push`). Commit docs/code changes as work progresses. Not tracked (see `.gitignore`): `build/` (regenerable run data and
bitstreams), `.venv312/`, `__pycache__/`, `firmware/out/` (rebuild with `firmware/build_*.sh`; deployed
firmware files are tracked in `patches/`), and third-party downloads in `docs/` (datasheets, data books,
repository clones — re-download from the links in `docs/README.md`).

## How to run things (cheat sheet)
```bash
cd ~/Desktop/bitstream-mapping-claude
S=C47D0549D1C3DCA2
firmware/health_check.sh                                            # original pulsecount, ring16 (1 eval)
ICEFARM_SERIAL=$S .venv312/bin/python tone/stage6_test.py           # detector + controls via `tone`
ICEFARM_SERIAL=$S .venv312/bin/python tone/dither_state_test.py     # locked vs dithered via `tone`
python3 tone/selftest_client.py                                     # sequences + fitness, offline
firmware/health_check_serial.sh <serial>                            # health check of any board
.venv312/bin/python tone/thompson_check.py | tone/twoin_check.py | tone/fabric_check.py   # offline checks per mode
nice python3 tone/diversity.py r2c r2n                              # diversity of the continuous runs
touch build/evolve/r2c/STOP                                         # stop a continuous run gracefully
```
Evaluating a circuit from Python: `ToneClient(...).reserveSpecific([S])`, then
`evaluate([(bin_path, sequence.header(seq, 1000, 10000, clk=1, report="high"))])` → per-segment dicts
(`tone`, `dur_us`, `high_us`, `high_ns`, `edges`, `tone_edges`, `adc1_01mv`, `adc3_01mv`); fitness with
`fitness.fitness_thompson(segments)`. The client refuses unsafe bitstreams (S4) before sending.

## Rules agreed with the user (important)
- Boards are used only for what the user approved (table above), reserved through the iCEFARM client API.
  **Never open `/dev/ttyACM*` directly** — the worker owns the 8 boards.
- The user is **remote**: be conservative; small steps; stop at the first unexpected result; a health
  check (`firmware/health_check_serial.sh <serial>`) after every hardware step.
- Hardware runs, firmware swaps, new firmware on boards, and **any iCEFARM container change need the
  user's go-ahead**. Offline work (building, simulating) is fine.
- iCEFARM changes: **always `docker compose -p icefarm ...`, `--no-build --pull never`, `--dry-run`
  first**, no reservations active, a rollback tag/file ready; after a restart count 8 `[ReadyState]`
  lines in `docker logs icefarm-worker-1` (the database briefly lags).
- New firmware builds: reproducibility check (`firmware/repro_variant.sh` / rebuild + compare) and the
  disassembly safety checks before a board sees them.
- FPGA designs must never drive pins the RP2350 drives: **pin 26** (tone, GPIO 24, no series resistor)
  and **pin 35** (clock, GPIO 21). Evolution changes graphs only; IO comes from the fixed template;
  the firmware interlock + client verifier enforce it.
- Show documentation links for approval before downloading anything.
- Never edit code that a live run re-imports (`tone/evolve.py`, `tone/continuous.sh` while r2c/r2n run).
- Applying an iCEFARM image restarts the worker and re-flashes **all 8 boards** — stop running experiments first.

## Read next
| Doc | For |
|---|---|
| `01_ICE40_BITSTREAM_AND_TILES.md` | How the .asc/.bin encode the chip; tile anatomy; quirks |
| `02_GRAPH_TO_ASC_MAPPING.md` | Graph model, bit subsets, mux encodings, router, mutations |
| `03_SPAN_ROUTING_AND_IO.md` | I/O template, output pins, span router, **measured GPIO↔FPGA pin map** |
| `04_HARDWARE_AND_ICEFARM.md` | Boards, iCEFARM kinds, firmware contracts, how to run tests |
| `05_FIRMWARE_V2.md` | pulsecount_v2 firmware, safety net, PIO/loader finding, variants |
| `06_RESULTS_LOG.md` | Every experiment and hardware run, with numbers |
| `07_DECISIONS_AND_OPEN_QUESTIONS.md` | What the user decided; open questions; findings; future ideas |
| `08_FILE_INDEX.md` | Every script/output and how to run it |
| `09_TONE_DISCRIMINATION_PLAN.md` | Tone task: decisions, safety, protocol, staged test plan + results |
| `10_VARMAX_RESULTS_SURVEY.md` | VarMax results on disk (iCEstick legit; pico2-ice = noise) |
| `11_DIGITAL_VS_ANALOG_READOUT.md` | Simulation: how the readout changes the tone task's difficulty |
| `12_DITHERING.md` | Dithered readout: concept, implementation, deployment, hardware comparison |
| `13_GRID_MODES.md` | Grid-based genomes for evolution: routing limits, the modes (incl. zigzag, Thompson cell), figures |
| `14_STAGE7_LOG.md` | Stage 7 evolution: design as built, issues + fixes (lessons for other modes), run results |
| `15_TWO_INPUT_FULL_FABRIC.md` | Mode 1 (2-input, per-node choice, full fabric): design, offline verification, hardware test plan |
| `16_MODULAR_SYSTEM_DESIGN.md` | DRAFT: configuration-driven modular system (DEAP + QD), digital task suite assessment, questions |
| `19_BGM_V1_DECISIONS.md` | **bgm v1: the user's 24 decisions, target repo layout, milestones (authoritative)** |
| `18_QD_LIBRARY_RESEARCH.md` | QD libraries vs DEAP: candidates, release data, recommendation (DEAP + pyribs) |
| `17_DIGITAL_TASK_PILOT_PLAN.md` | Digital task pilot (delay line, `stream` firmware): plan, decisions, progress |
| `README.md` | Index of downloaded references (pico2-ice, Lattice, RP2350, IceStorm, Thompson 1996, XC6200) |

Also: `../TODO.md` (living checklist; in the project root), `../FIRMWARE_TEST_PLAN.md` (v2 trial log),
`../patches/icefarm_pulsecount_v2/APPLY.md` (current worker image, rollback chain).
