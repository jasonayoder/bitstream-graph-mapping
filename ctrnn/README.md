# ctrnn/ — CTRNN compiler for the pico2-ice (kept separate from bgm)

Everything about the CTRNN work lives in this folder: notes, code and tests (user's instruction, 2026-12-09).
Nothing CTRNN-specific goes into `docs/`, `src/bgm/`, `tools/`, `TODO.md` or other shared files. The only mention
outside this folder is one row in `docs/index.md` that points here.

**Picking this work up? Read [`notes/00_RESUME.md`](notes/00_RESUME.md) first:** current state, a 2-minute
environment check, the next step, and the list of go-aheads with what each one unlocks.

## Status (2026-12-22)
- A complete CTRNN core exists and is verified in simulation: one bitstream runs any network of up to 14 neurons,
  bit for bit equal to the fixed-point model on Beer's two oscillators, with parameters loadable at run time over
  the input pin (`notes/05_CORE.md`). Random networks of sizes 1–14 are bit-exact too (`notes/06`).
- **It runs on hardware:** on board G (the only board released for this work) the read-out equals the model bit
  for bit, from the bitstream and after a run-time load (`notes/07_FIRST_HARDWARE_RUN.md`). No firmware was
  changed. The folder imports nothing from `bgm`.

## Contents
| Path | What |
|---|---|
| `notes/00_RESUME.md` | where to resume, go-aheads, things a new session must know |
| `notes/01_PLAN.md` | review, chip resource budget, decisions and answers, test ladder, Broccoli review |
| `notes/02_TOOLS_AND_REFERENCES.md` | Beer's reference files, tools, the nextpnr rebuild, simulator status, how to run things |
| `notes/03_REFERENCE_MODEL_AND_FORMATS.md` | the definition (Beer's Euler step), the fixed-point model, the format study |
| `notes/04_TOOL_PROBES.md` | hard-block builds, safety checks, simulation, block RAM bitstream map, DSP bits, Bok trial |
| `notes/05_CORE.md` | the core: how it works, verification, resources, limits |
| `notes/06_WIDER_CHECKS_AND_OPTIMISATION.md` | random-network checks, oscillator study, optimised core, what is not done |
| `notes/07_FIRST_HARDWARE_RUN.md` | the first runs on board G |
| `notes/08_BOARD_G_DEMOS.md` | long runs by chaining streams, coarse time steps, random networks on board G |
| `notes/09_PLAN_FIRMWARE_MULTI_STREAM.md` | plan (not built): firmware that continues a run across streams |
| `notes/10_PLAN_SENSOR_INPUTS_PENDULUM.md` | plan (not built): sensor inputs and motor outputs, inverted pendulum |
| `notes/11_PENDULUM_RIG_OPTIONS.md` | survey of published pendulum builds, parts and printed parts; recommendation |
| `results/` | hardware results with figures; one folder per session, each with a README |
| `rtl/core/` | the CTRNN core and its serial top |
| `ctrnn_fp/` | Python: port of Beer's Euler step (`beer.py`), fixed-point model (`fixed.py`), oscillation measures |
| `ref/`, `nets/` | driver that runs Beer's unchanged C++ class; the two-neuron oscillator in his file format |
| `rtl/probes/`, `sim/` | three hard-block probe designs; a simulation test bench that behaves like the stream2 firmware |
| `tools/` | fetch and build the reference, format study, probe build flow, simulation, block RAM map, Bok container |
| `tests/` | 26 tests (about 8 minutes): `cd ctrnn && ../.venv312/bin/python -m pytest -q` |
| `build/`, `refs/` | not in git: build outputs (including the rebuilt nextpnr) and downloaded reference files |

## Working rules
- New CTRNN files go here. Notes are numbered inside `notes/` (01, 02, …), independently of `docs/history/`.
- Files outside `ctrnn/` are not edited for this work, and nothing here imports `bgm`: the user may move this
  folder to its own repository (2026-12-22). It uses the repository's `.venv312` only as a Python with pytest.
- Anything this work needs changed outside the folder (a firmware state, the interlock, tool installs, downloads)
  is proposed to the user first.
- Hardware rules are the repository's: `docs/guide/operations.md` is binding; boards only through iCEFARM
  (board list and iCEFARM material: `lab/yatima/`).
- Place and route with nextpnr only: arachne-pnr bitstreams are refused by the firmware's header check (note 04).
- Commits for this work contain only paths under `ctrnn/`: other sessions work in the rest of the repository.
