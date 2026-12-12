# Status and roadmap

The ONE current-status page. Update it whenever something changes; the dated details live in the journal
(`docs/history/NN_*.md`). Local machine, boards and iCEFARM: [`lab/yatima/README.md`](lab/yatima/README.md).
The old checklist is archived (read-only) in [`docs/history/TODO_ARCHIVE_2026-12-11.md`](docs/history/TODO_ARCHIVE_2026-12-11.md).

## Now (2026-12-11, late evening)
- **Hardware:** 9 pico2-ice boards (A–I) in iCEFARM on yatima, worker image `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1`
  (= tone3 image + observation-only raw-line log; the `tone` state runs the UNCHANGED tone3 firmware). Host RAM fault fixed 2026-12-07 (15 GB, `memchk 12` = 0). Board I is the only analog-wired board.
  Details: [lab/yatima](lab/yatima/README.md).
- **Nothing running.** All 9 boards `available` and healthy.
- **Firmware hang — cause found (journal 28):** it depends only on the **length of the tone result line**: L ≡ 116
  (mod 128) bytes (628, 756, 884) → the next upload hangs, 8/8; every other length 0/561. The burst then ends on a full
  64-byte packet, the closing zero-length packet never arrives, and the last 64 bytes (with the ready line) stay in a
  half-full 128-byte cdc-acm buffer on the host. Not electrical (constant 0 and FPGA-in-reset hang the same); the two
  requested variants (blocking ready line, FPGA held in reset) do not help. Fix candidate `tone4_s` built (one burst per
  line, no burst ends on a full packet) — **awaiting go-ahead to test it** (`hang_repro.py lengths`, deterministic).
  Until fixed, a tone run hangs whenever a result line hits a critical length (stream2 / pulse_count_v2 very likely too).
- **CI active** (GitHub Actions): `fast` (ruff + unit tests) on every push/PR, `slow` (IceStorm + arachne-pnr, offline
  equivalence with `legacy/`) nightly and on demand, `docs` (strict build; Pages deploy once the repo is public). All green.
- **Docs site on yatima:** http://127.0.0.1:8008 (`systemctl --user status bgm-docs`; live reload; see the lab README).
- **Legacy:** runs r2c / r2n / d8a retired (2026-12-11); the research code is in [`legacy/`](legacy/README.md).
- **Die temperature is not recorded** (the sensor reading is contaminated by FPGA activity; docs/guide/operations.md).

## Recent results (newest first)
| Date | What | Where |
|---|---|---|
| 12-11 | Firmware hang explained: result-line length L ≡ 116 mod 128 → lost last 64 bytes (8/8 vs 0/561); not electrical | [28](docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md), `results/2026-12-11_hang_rootcause/` |
| 12-11 | Firmware hang reproduced: follows two specific glitchy circuits left on the FPGA; the ready line is lost | [27](docs/history/27_FIRMWARE_HANG_PLAN.md), `results/2026-12-11_hang_repro/` |
| 12-11 | Repository reorganised (legacy/, lab/yatima/, examples/, STATUS); CI enabled; docs site | `README.md` |
| 12-10 | Oscillation MAP-Elites, board I, 10,016 evaluations: 591/736 cells; validated: steady oscillators reproduce above ~3 MHz, below that the elites are erratic | [26](docs/history/26_PULSECOUNT_TASK.md), `results/2026-12-10_qd_oscillation_boardI/` |
| 12-10 | Pulse-count (target frequency) task: 10 MHz solved from the run-1 seed in 40 generations; 1 MHz and 5 MHz not solved | [26](docs/history/26_PULSECOUNT_TASK.md) |
| 12-09 | Interleaved knockouts: two unconnected nodes change the oscillator on 3 boards, with board-specific sign | [25](docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| 12-08 | VarMax replicate: fitness 0.47 (run 1: 0.19), a different 8-node circuit | [25](docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| 12-05…07 | Input-free VarMax, ablation tool, digital-vs-analog readout, cross-board study | [22](docs/history/22_VARMAX_INPUT_FREE.md)–[24](docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| 12-03/04 | bgm on hardware (H0–H14 pass), task suite on hardware (none solved) | [20](docs/history/20_BGM_HARDWARE_ROLLOUT.md), [21](docs/history/21_SUITE_ON_HARDWARE.md) |

## Roadmap
**Next**
- Firmware hang (journal 28): with the user's go-ahead, test the fix `tone4_s` (`hang_repro.py lengths` 628/756/884, e.g.
  10 rounds → 0 hangs expected), then a pairs/replay soak and the regression stages, then make it the `tone` firmware;
  apply the same fix to stream2 / pulse_count_v2; then the worker-side result timeout as mitigation; report upstream.
- Further refactoring of the repository (user guidance to come).
- Pulse-count stepping stones toward 1 MHz: 10 → 5 → 2 → 1 MHz, seeded from the validated ~2 MHz elites (journal 26).
- Reproduce one legacy result with bgm (the rest of M8).
- Presentations (`presentations/`): rework and extend (user guidance to come).

**Soon**
- QD: noise handling during the run (re-measure elites), per-board archives and cross-board transfer of elites.
- Valid temperature reading: sample the sensor with the FPGA unconfigured (firmware change) or an external sensor.
- Board C runs oscillators ~4× slower than the others: find out why before timing-sensitive runs on it.
- A better VarMax fitness (the 10 kS/s variance is an aliasing comb, history/24).
- Ablation follow-ups: Thompson-mode and analog-tone adapters on hardware; edge counter above 24 MHz.
- Multi-seed hardware vs sim comparisons (one seed each so far).

**Later / parked**
- Publish the docs on GitHub Pages when the repository goes public (Settings → Pages → Source: GitHub Actions).
- Report iCEFARM issues upstream (`Reader.waitUntilPulse()` has no timeout — the hang leaves boards stuck;
  `ControlDatabase.extend` returns one row; `variance` state hangs; RP2040 boards grabbed and marked broken).
- Firmware: build and host-test the RP2350 firmware in CI (needs a public builder image).
- Integrator RC parts for the analog readout (docs/history/09 §11.1b); wire a second analog board.
- Modes: torus/folded layouts and RAM-column crossings for the 4-input modes; debounce m ≥ 4, tone-discrim T = 16.
- Async QD scheduling.
- CTRNN compiler: separate work in [`ctrnn/`](ctrnn/README.md).
