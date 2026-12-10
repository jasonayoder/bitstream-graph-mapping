# bitstream-graph-mapping (bgm)

Evolvable-hardware research on **Lattice iCE40UP5K** FPGAs (pico2-ice boards on an iCEFARM worker). Circuits are
compiled **directly to bitstream bits** (no yosys/nextpnr), so genome changes become small, predictable bit
changes. Task families: Thompson-style **analog tone discrimination** and the user's **digital task suite**
(delay line, sequence detectors, counter, debouncer, digital tone). The new modular package **`bgm`** (decisions:
[0001](decisions/0001-bgm-v1.md)) is being built in `src/bgm/`; the original research code lives in `legacy/`
(until it moves, at the repo root and in `tone/`).

**New session? Read this page, then [decisions/0001](decisions/0001-bgm-v1.md), then the
[operations guide](guide/operations.md).** Detailed history of everything so far: [history/](history/00_START_HERE.md).

## Status (2026-12-07, before a planned reboot)
- **State at the reboot of 2026-12-07:** nothing is running; all 9 boards `available`, no reservations; worker image
  `bmc/icefarm:v2-tone5-stream2-tone2`; everything is committed and pushed. **After the reboot:**
  `tools/icefarm_up.sh` (plan) → `tools/icefarm_up.sh --go --health` (expects 9 boards; [startup guide](guide/icefarm-startup.md)).
  The reboot is a chance to run memtest86+ (Ubuntu boot menu) for the RAM fault below. Legacy runs r2c/r2n/d8a stay
  stopped (checkpoints kept in `build/evolve/`); bgm runs are started on request.
- **New direction, planning only (2026-12-09):** a hardware-aware CTRNN compiler (DSP blocks + block RAM, parameters
  changeable without synthesis). Review, resource budget, open decisions D1–D10 and the test ladder are in
  [25](history/25_CTRNN_COMPILER_PLAN.md). No code and no hardware runs until the user answers the decisions.
- **Latest work (2026-12-05 … 07):** input-free clockless VarMax on the wired board I ([22](history/22_VARMAX_INPUT_FREE.md));
  ablation tool `tools/ablation.py` — no agent needed ([23](history/23_ABLATION_VARMAX.md)); digital-vs-analog readout
  and cross-board study ([24](history/24_DIGITAL_VS_ANALOG_PROXY.md)).
- **⚠ Host RAM fault — all hardware runs stopped since 01:30.** Evidence and next steps:
  [history/19](history/19_HOST_RAM_FAULT.md) (12 segfaults in unrelated programs 01:25–01:29, user-space test:
  corrupted words only at ~19 GB in use; none since). Waiting for the user: memtest86+, module replacement, then
  `tools/memchk.py 12` = 0. iCEFARM is up and idle (all 8 boards `available`).
- **Hardware rollout done (2026-12-03, user-approved, low memory):** H0–H14 + H6 PASS — every bgm mode and backend
  works on hardware and equals the model (718/718 settling genomes); all 11 reference circuits score 1.0 on hardware;
  stream2 image applied (M7). Hardware evolution, seq-detect 10: seeds 0.837 / 0.490 / 0.942 vs sim 3/5 at 0.942
  (plateau below 0.95). Details: [history/20](history/20_BGM_HARDWARE_ROLLOUT.md).
- **Task suite on hardware (2026-12-04):** all 11 settings run on 5 boards (microbial pop 128, 2.5 h each): none solved;
  best held-out falling edge 0.942, debounce-2 0.900, seq 101 0.881, seq 1101 0.857. Sim: pop 128 + 40k evaluations
  solves the falling edge (1/3 seeds); QD did not help ([history/21](history/21_SUITE_ON_HARDWARE.md)).
- **Input-free, clockless VarMax (2026-12-05/06, board I):** tone2 firmware (`tonesrc=none` + ADC1 variance), `no_input`
  layout; 3 h microbial run: best circuit re-measured 767–776 counts (fitness ≈ 0.19, repeatable), an 8-node
  autonomous oscillator ([history/22](history/22_VARMAX_INPUT_FREE.md)).
- **Ablation (2026-12-06):** `tools/ablation.py auto` (no agent needed; twoin + thompson; varmax, tone and digital
  tasks). VarMax oscillator: besides the 2 core nodes, 4 logically dead components change it by 8–12 % and 4 by ≈ 1 %
  (all wired to the core); 56 unconnected nodes: nothing reliable ([history/23](history/23_ABLATION_VARMAX.md)).
- **Digital vs analog readout (2026-12-06):** the edge counter is exact to 24 MHz; the analog VarMax fitness is an
  aliasing comb against its 10 kS/s sampling. Digital is the better instrument for ablation / cross-board tests (97 %
  agreement, 6× less noise), only a rough predictor of the analog fitness ([history/24](history/24_DIGITAL_VS_ANALOG_PROXY.md)).
- **Cross-board (2026-12-07, digital readout, boards A–I):** the evolved oscillator runs on all nine boards at
  5.6–19.9 MHz; the five large "logically dead" knockout effects replicate on every board (−8 … −42 %); board C is
  4× slower than the rest ([history/24 §C](history/24_DIGITAL_VS_ANALOG_PROXY.md)).
- **After a reboot:** bring iCEFARM back with `tools/icefarm_up.sh --go` → [iCEFARM startup](guide/icefarm-startup.md).
- **bgm v1** (package `src/bgm/`, [using bgm](guide/using-bgm.md), [architecture](reference/architecture.md)):

  | Milestone | State |
  |---|---|
  | M1 skeleton, docs, licence, tests layout | done (CI/Pages workflows parked in `ci/`: token lacks `workflow`/`pages` scopes) |
  | M2 chip / route / phenotype core | done — equal to the legacy code (tables, IO template, routes, tracer, interlock) |
  | M3 modes | done — `twoin` (own/0 inputs, pin gene, full fabric; 8×8 bit-identical to the hardware-proven pilot), `thompson` (bit-identical to stage 7), `onein`, `zigzag`, `alt4` (one island, dead-end); torus/folded layouts: later |
  | M4 tasks + sim | done — digital suite, analog tone task (noise-aware fitness, counterbalanced sequences), references for delay line, seq-detect (any pattern ≤ 7), pulse counter (k ≤ 4), debounce (m = 2, 3), tone-discrim (T = 2, 4, 8); compiled Step model (~14 ms per 2,048-cycle evaluation) |
  | M5 algorithms, runner, recorder, CLI | done — DEAP GA family + pyribs QD (map_elites, cma_mae, novelty, dns); `bgm run/resume/validate/report/list/info`; async QD scheduling: optional, open |
  | M6 iCEFARM backends + hardware stages | done — H0–H14 PASS on hardware 2026-12-03 ([history/20](history/20_BGM_HARDWARE_ROLLOUT.md)) |
  | M7 firmware | done — stream2 (multi-output `outs=`, RP2350 `temp_c`) **applied 2026-12-03**; H6 multi-output probe and H1 regression PASS on hardware |
  | M8 legacy move + reproduction | waiting: tied to restarting (or retiring) r2c/r2n/d8a — user decision after the RAM fix |

  Tests: 101 fast (no IceStorm needed), 29 slow (offline: equivalence with legacy, read-back verification of every
  mode variant, firmware host tests, yosys probe simulation), hardware stages H0–H6 (marker `hw`).
- **First bgm result (simulation):** seq-detect 1101 on the 8×8 core arm (own/0 + pin gene, microbial GA) solved,
  held-out 0.974 after 24,372 evaluations (`results/2026-12-02_seq1101_fabric8_core_sim/`). Delay line d = 8 with
  the Thompson GA (pop 50, 300 generations): not solved (0.51), like d8a on hardware.

### Research history (legacy code, `docs/history/`)
- **Compiler foundations** (`graph_asc.py`, `span_route.py`, `tone/designs.py`): graph → .asc → .bin, local
  + span routing, any of the 10 RP2350-shared pins; verified offline (full fabric) and on hardware (`06`).
- **Grid modes** (`13`): routability of 1-input, 2-input, 4-input alternating/zigzag (zigzag chosen over
  skewed), Thompson cell; regions center/full, folded torus, RAM-column span crossings (chip tables).
- **Thompson-cell mode** (`14`): built, verified, hardware controls PASS. Run r1 (raw fitness): selection
  followed readout noise. **Continuous runs 2026-11-30 20:37 → 2026-12-02 01:30:** r2c clocked on board A, r2n clockless
  on board B, calibrated fitness, `tone/continuous.sh`, 6-hourly check-ins with diversity metrics
  (`tone/diversity.py`). r2c rose to ~0.17 (best 0.39) but its top genomes do **not** discriminate on board C
  and not on board A either (sign-random, large variance): noise selection, not discrimination; both populations converged by gen ~40.
- **Mode 1, 2-input full fabric** (`15`): built, verified offline, **hardware H0–H5 PASS on board C**.
- **Digital task pilot** (`17`): delay line d = 8 on an 8×8 fabric, new **`stream` firmware** (stepped clock,
  bit per cycle, zero start). Worker image **`bmc/icefarm:v2-tone5-stream1` applied 2026-12-01**; hardware
  stages S0–S5 all PASS on board D (bit-for-bit = model; reference delay line BA 1.0); **evolution run d8a
  ran on board D 2026-12-01 21:59 → 2026-12-02 01:29 (gen 119, best BA 0.517)** (`tone/continuous_fabric.sh`).
- **Modular system → `bgm` v1**: all decisions made 2026-12-02 ([decisions/0001](decisions/0001-bgm-v1.md)); implementation in milestones M1–M8 (full autonomy).
- **Readout/analogue**: dithered digital readout default (`12`); integrator parts + solderless options and
  multi-circuit ADC map in `09` §11.1b/§11.5 (site visit).
- **Git**: repository created 2026-12-01, pushed to `github.com/jasonayoder/bitstream-graph-mapping-claude` (private; push with the gh credential helper, see `CLAUDE.md`).

## Boards
All eight are in the iCEFARM worker; **none is in use** (runs stopped for the RAM fault).
| Board | Serial | Last use |
|---|---|---|
| A | C47D0549D1C3DCA2 | r2c (Thompson cell, clocked) until 2026-12-02 01:30, checkpoint gen 280 |
| B | EFB54F1CAC02552B | r2n (Thompson cell, clockless) until 01:27, checkpoint gen 280 |
| C | 0DD72323B12CBB01 | mode-1 hardware tests, r2c re-test |
| D | 776AD2A4E188A95A | d8a (digital delay line, `stream`) until 01:29, checkpoint gen 119 |
| E–H | 34F650D6EEA51406, 800CE6BD9F87C6F5, B6E59229BFBEB098, BD034A15C6F8EA5C | unused (allowed for bgm, decision 24) |
| I | 28D025075881B72E | **analog-wired** (added 2026-12-05): header soldered on J3 rows 27/26 … ~1/G, wire J3-9 (ICE_27) → J3-19 (ADC1); integrator not fitted. ADC1 check PASS: pin 27 high 3,300 mV, low 3 mV, tone 1,651 mV ([wiring](figures/pico2ice_J3_wiring.png)) |

Worker image: **`bmc/icefarm:v2-tone5-stream2-tone2`** since 2026-12-05 (tone2: input-free variance mode); before: `v2-tone5-stream2` since 2026-12-03 04:18 (states `pulsecount`, `pulsecount_v2`, `tone`,
`stream` = stream2 firmware: multi-output `outs=`, `temp_c`); rollback `v2-tone5-stream1`.

## Where things are
| Area | Location |
|---|---|
| New package | `src/bgm/` ([architecture](reference/architecture.md), [using bgm](guide/using-bgm.md)); configs in `configs/` |
| Tests | `tests/unit` (fast), `tests/slow` (offline checks), `tests/hw` (hardware stages) |
| Research code (to move to `legacy/`, M8) | repo root `*.py`, `tone/` |
| Firmware | `firmware/` (`tone_fw`, `stream_fw`, `stream2_fw`, build scripts, health checks) |
| iCEFARM overlays | `patches/icefarm_pulsecount_v2/` (applied chain), `patches/icefarm_stream2/` (staged) |
| Tools | `tools/icefarm_up.sh` (start iCEFARM), `tools/memchk.py` (RAM check) |
| Decisions | [docs/decisions/](decisions/0001-bgm-v1.md) |
| History (numbered docs 00–19, logs) | [docs/history/](history/00_START_HERE.md) |
| Run data | `build/` (legacy runs), `runs/` (bgm), not in git; summaries in `results/` |
| Checklist | `TODO.md` (repo root) |
