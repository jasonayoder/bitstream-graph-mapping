> **Historical (2026-12-01).** This index describes the layout before the reorganisation of 2026-12-11; the current map is in the repository `README.md` and [docs/index](../index.md).

# File index (project root = ~/Desktop/bitstream-mapping-claude)

## Core code
| File | Purpose | Run |
|---|---|---|
| `graph_asc.py` | Graph → .asc compiler, decompiler, placer, router, sim compare; self-test | `python3 graph_asc.py` (~1 min) |
| `experiment_lib.py` | Shared helpers: active switches, physical wires, net-level contention (alias-aware) | imported |
| `pulse_test.py` | I/O template, local output to pin 27, first 5 pulse bitstreams + offline checks | `python3 pulse_test.py` |
| `batch3.py` | multi-output designs (10 pins each) + mutants, offline checks -> `build/batch3/manifest.json`, `BATCH3.md` | `python3 batch3.py` |
| `batch3_run.py` | hardware run of batch 3 via `pulsecount_v2` (one board, all 10 channels per evaluation) | `ICEFARM_SERIAL=... .venv312/bin/python batch3_run.py` |
| `span_route.py` | Span router (any LC → pin), coverage, pin-27 demos, discovery design, IO-bit learning | `python3 span_route.py` |
| `batch2.py` | Batch 2 graphs + exact cycle-model predictor (`predict`) | `python3 batch2.py` (~10 min) |
| `pulse_run.py` | Hardware runner via iCEFARM (one board). Env: ICEFARM_SERIAL, REPEATS, RECOVERY_SECONDS | `.venv312/bin/python pulse_run.py [manifest.json] [names]` |
| `full_fabric_test.py` | 5,280-node stress test (`DENSITY=max` for 4 inputs/node) | 3 / 14 min |
| `analyze_rejections.py` | Classify why dense edges are rejected | `TILES=120 python3 analyze_rejections.py` |
| `experiment.py`, `run.sh` | First replication experiment (tile copy, .bin layout) | `./run.sh` |
| `tile_anatomy.py` | Bit categories, local-only genome test | `python3 tile_anatomy.py` |
| `grid_study.py` | Grid-mode routability (docs/13): regions, folded torus, zigzag, RAM-gap span router (PathFinder) | `python3 grid_study.py [route\|matrix\|thompson]` (matrix ~5 min, thompson ~30+ min) |

## Firmware (`firmware/`)
| File | Purpose |
|---|---|
| `Dockerfile`, `build.sh` | Private build image reproducing iCEFARM's firmware build; outputs to `out/` |
| `pulse_count_orig/` | Unmodified copy of iCEFARM's pulse firmware (reproducibility check) |
| `route_b_test.py` | route B test: discovery design via `pulsecount_v2`, checks all 10 channels + window_us |
| `route_a_step.sh` | one safe route-A step + health check (`<variant> <manifest> <repeats>`) |
| `repro_variant.sh` | rebuild one variant from scratch N times in throwaway containers, compare with `out/` (run before flashing a new build) |
| `stress_build.sh` | full `-j8` rebuild N times: counts gcc crashes, compares all `.uf2` with `out/` |
| `health_check.sh` | wait for ReadyState, then the original-firmware check |
| `make_discovery_tests.py` | per-channel discovery manifests (`1` = layout 1, `2` = layout 2) -> `build/fwtest/discovery*_ch<k>.json` |
| `pulse_count_v2/` | v2 source (`main.cpp`, two .pio, CMake variants s0 s1 s2 s3 s1w s2a s2b s2c s2x s2cr1-9 s2d s2dr1-9 s3d s3e; FEAT_LAYOUT 1 = loader-safe, 2 = measured pin map; s3e = the v2 to use) |
| `out/` | `deployed_pulse_count.uf2` (backup of the live file), rebuilt original, v2 variant .uf2/.elf |
| `route_a.py` | Swap the firmware file in the running worker for one run; always restores (SHA-checked) |
| `make_fwtests.py` | Builds `build/fwtest/*.json` and header-prefixed test files |
| `icefarm_v2_client.py` | Client for the route-B `pulsecount_v2` state |
| `README.md` | Firmware notes |

## Patches (`patches/icefarm_pulsecount_v2/`)
Route B overlay: `Dockerfile.overlay`, `compose.override.yml`, `PulseCountV2State.py`, patched
`Config.py` and `reservable__init__.py` (with `.orig` copies), `pulse_count_v2.uf2` (currently s3:
replace before use), `APPLY.md` (apply/rollback).

## Reports (root)
`TODO.md` (living checklist), `FIRMWARE_TEST_PLAN.md` (trial steps + results), `REPORT.md`,
`TILE_ANATOMY.md`, `GRAPH_ASC.md`, `FULL_FABRIC.md`, `FULL_FABRIC_MAX.md`, `PULSE_OFFLINE.md`,
`ROUTING.md`, `BATCH2.md`, `README.md`.

## Build outputs (`build/`)
| Path | Contents |
|---|---|
| `build/seed.asc` | arachne seed design (5-bit counter, clk pin 35); its IO tile (12,31) is the clock template |
| `build/pulse/` | first pulse bitstreams, `manifest.json`, `hardware_results.jsonl` (ALL hardware results), `ref_2khz.asc` (decoded iCEFARM reference) |
| `build/route/` | span-routed bitstreams, `manifest_pin27.json`, `manifest_discovery.json`, `routing_graph.pkl` |
| `build/batch2/` | batch 2 bitstreams + `manifest.json` |
| `build/fwtest/` | firmware trial test sets |
| `build/graph/` | compiler self-test and story outputs |

## Slides
`slides/` (bit anatomy, evolution genome), `slides2/` (graph ↔ .asc step by step), `slides3/` (tiles,
LCs, pins, tracks, routing, column buffers). Each has a .pptx, a .pdf and a builder script; node
modules live in `slides/node_modules` (others symlink to it).

## Environments
`.venv312/` (Python 3.12, icefarm==0.1.16) for hardware runs; system `python3` (3.10) for offline tools.
Docker images: `bmc-pico-fw-builder` (firmware builds; `firmware/build_tone.sh`, `build.sh`), worker overlay
`bmc/icefarm:v2-tone5` (deployed; older tags kept as rollbacks, see APPLY.md).

## Reference docs (`docs/`)
`docs/README.md` indexes the downloaded PDFs and repos: `pico2-ice/` (site, schematics, repo,
pico-ice-sdk), `lattice-ice40up5k/` (19 Lattice docs incl. datasheet, configuration TN-02001,
technology library TN-02026), `rp2350/` (datasheet, hardware design, C SDK, getting started), and
`bitstream/` (IceStorm docs, repo, chipdb-5k).

`docs/09_TONE_DISCRIMINATION_PLAN.md`: tone-discrimination plan and test stages (update its Status column).

Tone task files: `tone/edge_pulse.py` (dithering test circuits ep_L*), `tone/readout_sim.py` (readout simulation), `tone/detector.py` (hand-built detector, -> `build/tone/det_k3|det_k10.bin`), `tone/stage6_test.py`, `tone/tone_client.py` (client for the `tone` state), `tone/stage5b_test.py`, `tone/interlock.py` (+ `interlock.json`), `tone/sequence.py`, `tone/fitness.py`,
`tone/selftest_client.py`, `tone/designs.py` (-> `build/tone/`, `TONE_0D.md`); firmware
`firmware/tone_fw/` (`tone_parse.h`, `host_test.c`, `gen_interlock_h.py`, `main.cpp`, `tone.pio`) built by
`firmware/build_tone.sh` -> `firmware/out/tone_t0.uf2` (disarmed), `tone_t1.uf2` (armed).

## Figures (`figures/`)
| File | Purpose |
|---|---|
| `skewed_grid/*.png` | Grid-mode diagrams (docs/13): skewed grid physical/logical, square-grid track conflict, options 1–3 |
| `thompson_cell/thompson_cell.png`, `thompson_cell.py` | Mode 5 Thompson cell: 5 LCs per tile, pass-through example (docs/13) |
| `torus3d/folded_torus_3d.html` (interactive), `.png`, `torus3d.py` | Folded 4 × 4 torus on 2 × 2 tiles × 4 LC layers, 3D (docs/13) |
| `zigzag/zigzag_grid.png`, `zigzag/zig.py` | Zigzag 4-input grid (docs/13): physical layout + why each row type fits |
| `skewed_grid/draw.py`, `square.py`, `options.py` | Scripts that regenerate them (`python3 <script>`, writes PNGs to the current directory) |

## Stage 7 evolution (Thompson-cell mode, docs/14)
| File | Purpose | Run |
|---|---|---|
| `tone/thompson.py` | Thompson-cell genome (19 bits/cell), fixed routing template, LUT compiler, cell-level model, test genomes | imported |
| `tone/thompson_check.py` | Offline checks: template contention/stray, colbuf, decompile == intended, interlock, pin sim == model -> `THOMPSON_CHECK.md`, `build/thompson/template.pkl` | `.venv312/bin/python tone/thompson_check.py` (~3 min) |
| `tone/thompson_hw_controls.py` | Hardware controls (wire, inverted wire, constants, random) clock on/off | `ICEFARM_SERIAL=... .venv312/bin/python tone/thompson_hw_controls.py` |
| `tone/evolve.py` | DEAP evolution loop (Thompson GA, clocked + clockless populations alternating, checkpoint/resume, time box, anomaly stop) | `ICEFARM_SERIAL=... .venv312/bin/python tone/evolve.py --run NAME --until HH:MM [--resume]` |
| `tone/overnight_r1.sh` | Overnight run r1: 3 chunks + health checks (start detached: `setsid nohup tone/overnight_r1.sh &`) | |
| `tone/evolve_report.py` | Summarise a run (fitness per generation, plot) | `.venv312/bin/python tone/evolve_report.py r1` |
| `build/evolve/<run>/` | `run.log`, `overnight.log`, `gens.jsonl` (all genomes + fitness + segments), `best/*.bin`, `checkpoint.pkl` | |
| `tone/continuous.sh` | Continuous evolution on one board (3 h chunks + health checks; STOP file) | `setsid nohup tone/continuous.sh RUN SERIAL MODE &` |
| `firmware/health_check_serial.sh` | Health check for any board | `firmware/health_check_serial.sh <serial>` |
| `tone/calibrate_wire.py` | Thompson calibration from the wire circuit -> `tone/calibration_<serial>.json` | `ICEFARM_SERIAL=... .venv312/bin/python tone/calibrate_wire.py` |
| `tone/evolve_confirm.py` | Re-test top genomes of a run with repeats | `ICEFARM_SERIAL=... .venv312/bin/python tone/evolve_confirm.py RUN` |

## Mode 1: two-input full fabric (docs/15)
| File | Purpose | Run |
|---|---|---|
| `tone/twoin.py` | genome (9 bits/node), template (120 crossing span paths), compiler, node model, test genomes | imported |
| `tone/twoin_check.py` | offline checks incl. active-switch net tracer -> `TWOIN_CHECK.md`, `build/twoin/template.pkl` | `.venv312/bin/python tone/twoin_check.py` (~10 min) |
| `tone/twoin_hw_tests.py` | staged hardware tests H1-H3 | `--stage all --dry-run`; on hardware one stage at a time |
| `tone/evolve_grid.py` | grid-generic copy of evolve.py (`--grid thompson|twoin`) | as evolve.py |

## Analysis
| File | Purpose | Run |
|---|---|---|
| `tone/diversity.py` | genotypic + behavioural diversity per generation from gens.jsonl -> diversity.md/.png | `python3 tone/diversity.py RUN [RUN...]` |
| `tone/evolve_report.py` | fitness plot + table of a run | `python3 tone/evolve_report.py RUN` |

## Digital task pilot (docs/17)
| File | Purpose | Run |
|---|---|---|
| `tone/fabric.py` | 8x8 fabric layout (clamped input tile, far-corner output), Step() model, Markov streams, balanced accuracy, reference circuits | imported |
| `tone/fabric_check.py` | offline checks incl. per-cycle pin simulation == model -> `FABRIC_CHECK.md`, `build/fabric/template.pkl` | `.venv312/bin/python tone/fabric_check.py` |
| `tone/fabric_hw_tests.py` | staged hardware tests S0-S5 (`--dry-run` offline) | one stage at a time on board D |
| `tone/evolve_fabric.py` | DEAP GA for the delay line (`--backend hw|sim`) | `ICEFARM_SERIAL=... .venv312/bin/python tone/evolve_fabric.py --run NAME --until HH:MM` |
| `tone/continuous_fabric.sh` | Continuous digital-task evolution on one board (3 h chunks + health checks; STOP file) | `setsid nohup tone/continuous_fabric.sh RUN SERIAL &` |
| `tone/stream_client.py` | iCEFARM client for the `stream` state (header/encode/decode) | imported |
| `firmware/stream_fw/` | stream firmware source (PIO stepped clock), `host_test.c` | `firmware/build_stream.sh` |
| `patches/icefarm_pulsecount_v2/StreamState.py`, `Dockerfile.stream`, `compose.override.stream.yml`, `compose.override.rollback-v2-tone5.yml`, `stream.uf2` | iCEFARM `stream` state overlay (image `bmc/icefarm:v2-tone5-stream1`, not yet applied) | see APPLY.md |

## Quality-diversity connector (docs/18)
| File | Purpose | Run |
|---|---|---|
| `tone/qd_connector.py` | DEAP + pyribs connector: `make_grid_archive`, `DeapBitEmitter` (DEAP bit-flip/crossover, private RNG), `QDRun` (ask/tell loop, repeats, checkpoint) | imported |
| `tests/test_qd_connector.py` | unit/integration tests T1-T12 | `.venv312/bin/python -m pytest -q tests/test_qd_connector.py` |
| `tone/qd_hw_smoke.py` | H1: connector on hardware (ask/tell batches, stream state), elites vs model | `ICEFARM_SERIAL=... .venv312/bin/python tone/qd_hw_smoke.py 10 20` |
| `tone/qd_fabric_check.py` | F1: MAP-Elites on the delay-line Step() model, elites -> bitstreams -> S4, resume | `.venv312/bin/python tone/qd_fabric_check.py` |
