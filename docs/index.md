# bitstream-graph-mapping (bgm)

Evolvable-hardware research on **Lattice iCE40UP5K** FPGAs (pico2-ice boards on an iCEFARM worker). Circuits are
compiled **directly to bitstream bits** (no yosys/nextpnr), so genome changes become small, predictable bit
changes. Task families: Thompson-style **analog tone discrimination** and the user's **digital task suite**
(delay line, sequence detectors, counter, debouncer, digital tone). The new modular package **`bgm`** (decisions:
[0001](decisions/0001-bgm-v1.md)) is being built in `src/bgm/`; the original research code lives in `legacy/`
(until it moves, at the repo root and in `tone/`).

**New session? Read this page, then [decisions/0001](decisions/0001-bgm-v1.md), then the
[operations guide](guide/operations.md).** Detailed history of everything so far: [history/](history/00_START_HERE.md).

## Status (2026-12-02)
- **⚠ Host RAM fault, all runs stopped (2026-12-02 01:25–01:33).** A burst of segfaults in unrelated programs
  (arachne-pnr, icebox_vlog, iceunpack, python) made the S4 verifier refuse bitstreams, so r2n and d8a stopped
  themselves; r2c was stopped by hand. All three boards passed their health checks afterwards. A userspace RAM
  pattern test found **1,163 corrupted 64-bit words when ~19 GB of the 32 GB were in use** and none at 1–2 GB:
  a bad physical-memory region (i5-2400, non-ECC). Hardware safety holds because S3 also runs in the RP2350
  firmware, independent of host RAM. Runs stay stopped until the RAM is tested (memtest86+) and fixed; see
  [operations](guide/operations.md#host-memory-fault-2026-12-02).
- **bgm v1** in progress — milestones M1–M8 in [decisions/0001](decisions/0001-bgm-v1.md). Done: M1; M2 (chip,
  route, pack, phenotype layer, generic read-back verifier; equal to legacy); all five modes (`twoin` incl. own/0 and the pin gene, 8×8 bit-identical to the hardware-proven pilot; `thompson` bit-identical to stage 7; `onein`, `zigzag`, `alt4` verified offline); digital task suite;
  DEAP GA family + pyribs QD; sim backend (compiled Step model, ~40× faster); config/recorder/runner/CLI
  ([using bgm](guide/using-bgm.md)). Also done: analog tone task, iCEFARM
  stream/tone backends (fake-client tested), stream2 firmware (multi-output + temperature; image built, not applied).
  Waiting for the RAM fix: hardware stages (tests/hw), applying stream2, M8 legacy move.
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
  ran on board D 2026-12-01 21:59 → 2026-12-02 01:29 (gen 119, best BA 0.517)** (`tone/continuous_fabric.sh`).
- **Modular system → `bgm` v1**: all decisions made 2026-12-02 (`19`); implementation in milestones M1–M8 (full autonomy).
- **Readout/analogue**: dithered digital readout default (`12`); integrator parts + solderless options and
  multi-circuit ADC map in `09` §11.1b/§11.5 (site visit).
- **Git**: repository created 2026-12-01, pushed to `github.com/jasonayoder/bitstream-graph-mapping-claude` (see "Repository").

## Boards
| Board | Serial | Use |
|---|---|---|
| A | C47D0549D1C3DCA2 | r2c (Thompson cell, clocked), continuous |
| B | EFB54F1CAC02552B | r2n (Thompson cell, clockless), continuous |
| C | 0DD72323B12CBB01 | mode-1 hardware tests, r2c re-test; free |
| D | 776AD2A4E188A95A | d8a (digital delay line, `stream`), continuous |
Unused so far: 34F650D6EEA51406, 800CE6BD9F87C6F5, B6E59229BFBEB098, BD034A15C6F8EA5C (unused).

## Where things are
| Area | Location |
|---|---|
| New package | `src/bgm/` (layout in [reference/architecture](reference/architecture.md)) |
| Research code (to move to `legacy/`) | repo root `*.py`, `tone/`, `firmware/`, `patches/` |
| Decisions | [docs/decisions/](decisions/0001-bgm-v1.md) |
| History (numbered docs 00–18, logs) | [docs/history/](history/00_START_HERE.md) |
| Run data | `build/` (legacy runs), `runs/` (bgm), not in git |
| Checklist | `TODO.md` (repo root) |
