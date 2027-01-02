# Status and roadmap

The ONE current-status page. Update it whenever something changes; the dated details live in the journal
(`docs/history/NN_*.md`). Local machine, boards and iCEFARM: [`lab/yatima/README.md`](lab/yatima/README.md).
The old checklist is archived (read-only) in [`docs/history/TODO_ARCHIVE_2026-12-11.md`](docs/history/TODO_ARCHIVE_2026-12-11.md).

## Now (2027-01-02)
- **Hardware:** 8 pico2-ice boards (A–G and I; H removed 2026-12-18) in iCEFARM on yatima, worker image `bmc/icefarm:bgm-v4-1` (since
  2026-12-15: clocked-digital-stream **v4** with patch uploads in production, timed-analog-measurement v5 as the patch
  option, disarmed twins for interlock tests; journal 31): states and firmware **timed-analog-measurement** (analog tone, frequency, variance tasks; formerly
  tone), **clocked-digital-stream** (digital tasks; formerly stream), **edge-counter-10ch** (formerly pulsecount_v2) —
  all with the USB hang fix — plus the observation-only raw-line log. Default override of `lab/yatima/icefarm_up.sh`.
- **Running now (written 2027-01-02, 10:15):**
  - **Boards A, B, D, E, F, G, I — item 25** (which physical effect moves the pulse ring's balance;
    `pulse_decay/PLAN_MECHANISMS.md`), 48 hours per board, data in `runs/pulse_decay/mech_<board>/`. A, D, F, I have
    ended (health checks passed), B, E, G run until about 20:40. **Start no other hardware work on any of the seven
    boards before all of them have ended (about 20:45):** they share one USB supply, and effects of the supply are
    part of the test.
  - **Board C — item 33** (`pulse_decay/start_item33b.sh`, from the frozen code copy `runs/snapshots/item33_search/`:
    do not edit): the 48-node reservoir search continued from its four best networks
    (`runs/pulse_decay/evo_C48_more/`, until about 12:20), then a second one from other random networks
    (`evo_C48_s2/`, until about 17:25).
- **Next: item 32, all eight boards**, go-ahead given by the user on 2027-01-02 for the time after item 25 (about
  20:45): do the networks found on board C work on other chips, then searches judged on several boards overnight.
- **Waiting for the user:** item 20 (the GLaDOS trial: which downloads are allowed). Open to a veto: the
  equaliser's second attempt (item 33) is planned with links that take the time they are meant to take, not with the
  pass-through node recommended on 2027-01-01; it starts only after a second check of such links on the chip has
  passed (the first, on 2027-01-02, missed its rule by one point).
- **Finished lately:** item 31 on 2027-01-02 08:44 (journal 46: a map of 24-node reservoirs, memory against nonlinear
  processing, 90 combinations, totals up to 18 of 24; a second pair of searches on the configurable bitstreams, 16.2
  and 14.1 of 24, whose winners lose between nothing and 57 % on the other bitstream); item 30 on 2027-01-01 19:47
  (journal 45: an equaliser found by search reaches an error rate of 3.4 %, where plain delay lines would give 0.42 %;
  searches without the toolchain reach 18.4 and 16.7 of 24 on the two configurable bitstreams); item 29 on 2027-01-01
  09:05 (journal 44: 24-node networks at 20.8 of 24, 48-node networks at 30.9 of 48; a fault in the board runner found
  and fixed; second generation of the configurable bitstream); item 24 on 2026-12-31 20:35 (journal 43: the pulse
  ring's balance moves with use). Board C was taken out of items 24 and 25 on 2026-12-30 (user) for the reservoir work
  (items 26 to 33; log `pulse_decay/RESERVOIR_NOTES.md`, journals 40–46). What can come next, and the state of every
  tool: `pulse_decay/RESERVOIR_ROADMAP.md`.
- **Before that:** item 23's 24-hour drift run of the pulse ring on all eight boards finished 2026-12-29 05:02
  (journal 39), item 22's arm D on 2026-12-26 23:52 (journal 38); health 8/8 PASS after both. Safety masks are
  version 4 (all rebuilt and validated on 2026-12-26).
- **Board H was taken out of the lab on 2026-12-18** (user): marked `removed` in `lab/yatima/boards.yaml` (entry kept for
  old results); `all` in configs/tools now means the 8 boards A–G and I; iCEFARM sees 8 boards; health 8/8 PASS.
  Comparisons with earlier nine-board studies use the boards both share.
- **Firmware hang — fixed in every bgm firmware (journals 28, 29):** the cause was a USB burst ending on a full 64-byte
  packet (result lines of 628/756/884 bytes). Fix (`TX_SAFE`) in tone4, stream3 and pulse_count_v2 s3f: after the fix
  0/61 critical uploads hung (unfixed 12/12); all regression stages pass. Reports for iCEFARM and TinyUSB are ready in
  `docs/reports/` (not sent; the user decides).
- **Work queue:** `WORKLOG.md` (the user's TODO list 0–9, approved 2026-12-12; item P = the fix, done → review).
- **CI active** (GitHub Actions): `fast` (ruff + unit tests) on every push/PR, `slow` (IceStorm + yosys; equivalence with the
  legacy code's frozen outputs, read-back verification) nightly and on demand, `docs` (strict build; deployed to GitHub Pages, https://jasonayoder.github.io/bitstream-graph-mapping/). All green. The `fast` job also prints two reports that never fail
  the build: readability (development rules) and the change map (what else to update for the pushed files, rule 7).
- **Fast safety check (2026-12-14):** validated safety masks let hardware runs skip the 2.9 s full bitstream decode
  for bitstreams that provably keep the verified pin configuration (S3 always; samples get S4);
  [`docs/guide/safety-checks.md`](docs/guide/safety-checks.md), `bgm safety build|status <config>`.
- **Docs site on yatima:** http://127.0.0.1:8008 (`systemctl --user status bgm-docs`; live reload; see the lab README).
- **Legacy:** runs r2c / r2n / d8a retired (2026-12-11); the research code was archived on 2026-12-14 (branch `archive/legacy`, tag [`legacy-final`](https://github.com/jasonayoder/bitstream-graph-mapping/tree/legacy-final/legacy)).
- **Die temperature is not recorded** (the sensor reading is contaminated by FPGA activity; docs/guide/operations.md).

## Recent results (newest first)
| Date | What | Where |
|---|---|---|
| 12-12 | Firmware, worker states and backends renamed after what they do (old names still accepted in configs) | [30](docs/history/30_FIRMWARE_AND_STATE_NAMES.md) |
| 12-15 | Patch uploads (digital default, analog option), BRAM layout and run-time writes, RP2350-only loop, parallel compiling, USB receive fix | [31](docs/history/31_PATCH_UPLOADS_AND_BRAM.md) |
| 12-15 | Node probe of the VarMax circuits: the signal at each node and what the reading wire changes (≈ 1 % vs up to a third) | [32](docs/history/32_NODE_PROBE_VARMAX.md) |
| 01-02 | Map of reservoirs and a second configurable pair (item 31): 24-node networks sorted by memory and nonlinear processing fill 90 cells; both grow together up to a memory of about 3, beyond it one costs the other, totals 17–18 of 24; on the two configurable bitstreams the first generation is ahead again (16.2 and 14.1), and a move to the other one costs a network between nothing and 57 % | [46](docs/history/46_RESERVOIR_MAP_AND_CONFIGURABLE_SEARCH_2.md) |
| 01-01 | A search judged by a task, and a search without the toolchain (item 30): the evolved 48-node equaliser reaches 3.4 % symbol errors (random 35–74 %, plain delay lines 0.42 %) — it was assembling delay lines, slowly because the links take longer than they are meant to (found 2027-01-02); searches over configurations of one bitstream reach 18.4 and 16.7 of 24, and the bitstream with the better wires did not win | [45](docs/history/45_EQUALISER_SEARCH_AND_CONFIGURABLE_SEARCH.md) |
| 01-01 | Reservoir search 2 (item 29): a second seed reaches 20.8 of 24, 48 nodes reach 30.9 of 48 (still rising, a recurrent kind of network); repeat-measurement tool, configurable bitstream, map of networks and task score all run on the chip; a second-generation configurable cell carries a copied signal through all 24 nodes where the first lost it after about 15 | [44](docs/history/44_RESERVOIR_SEARCH_2.md) |
| 12-31 | Pulse ring warm-up experiment (item 24): use causes the drift, not the room; boards warm 1.3–1.9 °C with heavy use, but temperature explains only a first part (+0.2 per °C) — ageing under use | [43](docs/history/43_PULSE_RING_TEMPERATURE.md) |
| 12-31 | Reservoir search (item 28): mutation and selection on the chip raise a 24-node Boolean network's processing capacity from 7.3 (best random) to 19.6 of 24 | [42](docs/history/42_RESERVOIR_SEARCH.md) |
| 12-31 | Reservoir benchmarks (item 27): capture fault fixed; processing capacity by order; aligned XOR network 62 of 162, parity of 3–5 bits at 100 % | [41](docs/history/41_RESERVOIR_BENCHMARKS.md) |
| 12-31 | Reservoir computing (item 26): the XOR time-delay node of Haynes et al. 2015 reproduced on board C; buffer pairs as a fading knob; echo state property measured; memory capacity 9.4 and XOR of earlier bits at 48 Mbit/s | [40](docs/history/40_RESERVOIR_XOR_DELAY.md) |
| 12-27 | Pulse decay Phase 1 (item 23): lifetime tunable from 2 laps to ≥ 3 million by switching in long-wire detours; pulses hold a width near balance; balance depends on chip, neighbouring activity and time | [39](docs/history/39_PULSE_DECAY_PHASE1.md) |
| 12-27 | Full fabric arm D (item 22): evolution extended seeded divider chains to 32 confirmed steady oscillators below 100 kHz on six boards (slowest 47 kHz; all also confirmed on another board) | [38](docs/history/38_FULLFAB_SUB100K.md) |
| 12-26 | Full fabric (item 22): hand-built divider chain steady at 68 kHz and 8.5 kHz on 7 boards; three evolution arms with a confirmed map found nothing steady below 100 kHz (seeded dividers kept at ≈ 560 kHz); confirmed maps are 99–100 % real | [38](docs/history/38_FULLFAB_SUB100K.md) |
| 12-22 | 4-day QD study finished (item 19): recipe = gate_loops start, 3 flips, crossover (67.8 % of the map after 12 h, reproducible); but only 30 % of a map's elites are confirmed (96 % above 4 MHz, 0 % below 100 kHz) and slow elites do not carry over to another board | [36](docs/history/36_QD4_STUDY.md) |
| 12-22 | Pulse-decay test (item 21, Phase 0 of the mortal-computing project): every unsustained pulse dies or fills the ring within a few laps; ≈ 0.3 ns per stage, direction set by the placement | [37](docs/history/37_PULSE_DECAY.md) |
| 12-20 | 4-day QD study, days 1–2 (item 19, interim): gate_loops start → 60 % of the map after 5 h, 64 % after 10 h (random start 31 %); robust across seeds; half of re-measured elites move cells | [36](docs/history/36_QD4_STUDY.md) |
| 12-18 | Seed generators (item 19): ten ways of building starting circuits from scratch, no search, nine boards overnight — gate_loops 17.8 %, loop_readout 16.7 % vs random 8.2 %; clean loops stall at 5 %; no drift between nights | [35](docs/history/35_SEED_GENERATORS.md) |
| 12-17 | Seed-pool study (item 19): seven seed pools vs pure random, all nine boards overnight — elites 20.6 %, coupled 17.0 % vs random 7.6 % map coverage; long loops only from designed seeds; slow steady candidates re-measured: 0 of 93 steady (lucky single measurements) | [34](docs/history/34_SEED_POOL_STUDY.md) |
| 12-16 | Slow-oscillator MAP-Elites (item 19): pilot; random baseline fills 4.5–11.8 % of the map in 1 h; hand-built rings of 8–64 nodes are very steady but no slower than 4.3 MHz on the 8×8 fabric; hand-built dividers halve exactly (÷2.00 on 9 boards) and stay as steady | [33](docs/history/33_SLOW_OSCILLATOR_SEARCH.md) |
| 12-12 | USB fix in all firmwares (tone4, stream3, s3f): 0/61 critical uploads hang (unfixed 12/12); regression stages pass; images applied | [29](docs/history/29_USB_FIX_ALL_FIRMWARES.md), `results/2026-12-12_usb_fix_all_firmwares/` |
| 12-12 | Firmware hang fixed: tone4_s 0/26 critical uploads, 0/600 replay (tone3 4/600) | [28](docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md) |
| 12-11 | Firmware hang explained: result-line length L ≡ 116 mod 128 → lost last 64 bytes (8/8 vs 0/561); not electrical | [28](docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md), `results/2026-12-11_hang_rootcause/` |
| 12-11 | Firmware hang reproduced: follows two specific glitchy circuits left on the FPGA; the ready line is lost | [27](docs/history/27_FIRMWARE_HANG_PLAN.md), `results/2026-12-11_hang_repro/` |
| 12-11 | Repository reorganised (legacy/, lab/yatima/, examples/, STATUS); CI enabled; docs site | `README.md` |
| 12-10 | Oscillation MAP-Elites, board I, 10,016 evaluations: 591/736 cells; validated: steady oscillators reproduce above ~3 MHz, below that the elites are erratic | [26](docs/history/26_PULSECOUNT_TASK.md), `results/2026-12-10_qd_oscillation_boardI/` |
| 12-10 | Pulse-count (target frequency) task: 10 MHz solved from the run-1 seed in 40 generations; 1 MHz and 5 MHz not solved | [26](docs/history/26_PULSECOUNT_TASK.md) |
| 12-09 | Interleaved knockouts: two unconnected nodes change the oscillator on 3 boards, with board-specific sign | [25](docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| 12-08 | VarMax replicate: fitness 0.47 (run 1: 0.19), a different 8-node circuit | [25](docs/history/25_REP2_VARMAX_TEMP_ABLATION.md) |
| 12-05…07 | Input-free VarMax, ablation tool, digital-vs-analog readout, cross-board study | [22](docs/history/22_VARMAX_INPUT_FREE.md)–[24](docs/history/24_DIGITAL_VS_ANALOG_PROXY.md) |
| 12-03/04 | bgm on hardware (all hardware test stages H0–H14 pass), task suite on hardware (none solved) | [20](docs/history/20_BGM_HARDWARE_ROLLOUT.md), [21](docs/history/21_SUITE_ON_HARDWARE.md) |

## Roadmap
**Next**
- Firmware hang: send the reports to iCEFARM / TinyUSB if the user wants (and check TinyUSB's tracker first); a worker-side
  result timeout as a local mitigation (the iCEFARM report has the patch).
- The user's TODO list in `WORKLOG.md` (items 0–9).
- Further refactoring of the repository (user guidance to come).
- Pulse-count stepping stones toward 1 MHz: 10 → 5 → 2 → 1 MHz, seeded from the validated ~2 MHz elites (journal 26).
- Reproduce one legacy result with bgm (the rest of milestone M8, moving the research code to legacy/).
- Presentations (`presentations/`): rework and extend (user guidance to come).

**Soon**
- QD: noise handling during the run (re-measure elites), per-board archives and cross-board transfer of elites.
- Valid temperature reading: sample the sensor with the FPGA unconfigured (firmware change) or an external sensor.
- Board C runs oscillators ~4× slower than the others — only in 1–2-node loops; in rings of 8+ nodes it is ~5 % faster
  (journal 33): find out why before timing-sensitive runs on it.
- A better VarMax fitness (the 10 kS/s variance is an aliasing comb: journal 24, digital vs analog readout).
- Ablation follow-ups: Thompson-mode and analog-tone adapters on hardware; edge counter above 24 MHz.
- Multi-seed hardware vs sim comparisons (one seed each so far).

**Later / parked**
- Publish the docs on GitHub Pages when the repository goes public (Settings → Pages → Source: GitHub Actions).
- Report iCEFARM issues upstream (`Reader.waitUntilPulse()` has no timeout — the hang leaves boards stuck;
  `ControlDatabase.extend` returns one row; `variance` state hangs; RP2040 boards grabbed and marked broken).
- Firmware: build and host-test the RP2350 firmware in CI (needs a public builder image).
- Integrator RC parts for the analog readout (journal 09, tone discrimination plan, §11.1b); wire a second analog board.
- Modes: torus/folded layouts and RAM-column crossings for the 4-input modes; debounce m ≥ 4, tone-discrim T = 16.
- Async QD scheduling.
- CTRNN compiler: separate work in [`ctrnn/`](ctrnn/README.md).
