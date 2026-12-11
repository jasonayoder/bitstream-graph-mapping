# Status and roadmap

The ONE current-status page. Update it whenever something changes; the dated details live in the journal
(`docs/history/NN_*.md`). Local machine, boards and iCEFARM: [`lab/yatima/README.md`](lab/yatima/README.md).
The old checklist is archived (read-only) in [`docs/history/TODO_ARCHIVE_2026-12-11.md`](docs/history/TODO_ARCHIVE_2026-12-11.md).

## Now (2026-12-11)
- **Hardware:** 9 pico2-ice boards (A–I) in iCEFARM on yatima, worker image `bmc/icefarm:v2-tone5-stream2-tone2-tone3`
  (tone3 firmware). Host RAM fault fixed 2026-12-07 (bad module removed, 15 GB, `memchk 12` = 0). Board I is the only
  analog-wired board. Details: [lab/yatima](lab/yatima/README.md).
- **Nothing running.** All 9 boards healthy (2026-12-11 00:30).
- **Open problem:** two slow, erratic oscillators (≈1 kHz and ≈3.6 kHz) hung the tone3 firmware during long held-out
  measurements (board stuck in `flashing_default`, fixed by restarting the worker); genomes kept in
  `results/2026-12-10_qd_oscillation_boardI/hang_elite_rank*.json`.
- **Legacy:** runs r2c / r2n / d8a are retired (2026-12-11); the research code moved to [`legacy/`](legacy/README.md).
- **Die temperature is not recorded** (the sensor reading is contaminated by FPGA activity; docs/guide/operations.md).

## Recent results (newest first)
| Date | What | Where |
|---|---|---|
| 12-10 | Oscillation MAP-Elites, board I, 10,016 evaluations: 591/736 cells; validated: steady oscillators reproduce above ~3 MHz, below that the elites are erratic | [26](docs/history/26_PULSECOUNT_TASK.md), `results/2026-12-10_qd_oscillation_boardI/` |
| 12-10 | Pulse-count (target frequency) task: 10 MHz solved from the run-1 seed in 40 generations; 1 MHz and 5 MHz not solved | [26](docs/history/26_PULSECOUNT_TASK.md) |
| 12-09 | Interleaved knockouts: two unconnected nodes change the oscillator on 3 boards, with board-specific sign | [25](docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| 12-08 | VarMax replicate: fitness 0.47 (run 1: 0.19), a different 8-node circuit | [25](docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| 12-05…07 | Input-free VarMax, ablation tool, digital-vs-analog readout, cross-board study | [22](docs/history/22_VARMAX_INPUT_FREE.md)–[24](docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| 12-03/04 | bgm on hardware (H0–H14 pass), task suite on hardware (none solved) | [20](docs/history/20_BGM_HARDWARE_ROLLOUT.md), [21](docs/history/21_SUITE_ON_HARDWARE.md) |

## Roadmap
**Next**
- Pulse-count stepping stones toward 1 MHz: 10 → 5 → 2 → 1 MHz, seeded from the validated ~2 MHz elites (journal 26).
- Reproduce one legacy result with bgm (the rest of M8; the repository reorganisation was done 2026-12-11).
- Firmware hang during long measurements: evidence and debugging plan in [journal 27](docs/history/27_FIRMWARE_HANG_PLAN.md)
  (offline review → worker timeout → replay → debug firmware → fix).
- Presentations (`presentations/`): rework and extend (user guidance to come).

**Soon**
- QD: noise handling during the run (re-measure elites), per-board archives and cross-board transfer of elites.
- Valid temperature reading: sample the sensor with the FPGA unconfigured (firmware change) or an external sensor.
- Board C runs oscillators ~4× slower than the others: find out why before timing-sensitive runs on it.
- A better VarMax fitness (the 10 kS/s variance is an aliasing comb, history/24).
- Ablation follow-ups: Thompson-mode and analog-tone adapters on hardware; edge counter above 24 MHz.
- Multi-seed hardware vs sim comparisons (one seed each so far).

**Later / parked**
- Enable CI and docs Pages: needs a token with `workflow`/`pages` scope; then move `ci/github-workflows/*.yml` to `.github/workflows/`.
- Report iCEFARM issues upstream (`ControlDatabase.extend` returns one row; `variance` state hangs; RP2040 boards
  grabbed and marked broken; boards stuck in `flashing_default`).
- Integrator RC parts for the analog readout (docs/history/09 §11.1b); wire a second analog board.
- Modes: torus/folded layouts and RAM-column crossings for the 4-input modes; debounce m ≥ 4, tone-discrim T = 16.
- Async QD scheduling.
- CTRNN compiler: separate work in [`ctrnn/`](ctrnn/README.md).
