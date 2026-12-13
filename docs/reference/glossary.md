# Glossary: the words, codes and numbers used in this project

Code, notes and older documents use short codes (S4, H7, M6, "decision 11", "journal 25"). This page says what each
one means, and explains the terms that recur everywhere. When you write, use the name — "the client verifier (S4)",
"decision 11 (algorithms)", "journal 25 (VarMax replicate and interleaved ablation)" — never the code alone
([development rules](../guide/contributing.md), rule 4).

## Terms
| Term | Meaning |
|---|---|
| **pico2-ice** | the board: an RP2350 microcontroller and a Lattice iCE40UP5K FPGA. Our lab has nine, named A–I (`lab/yatima/boards.yaml`) |
| **RP2350** | the board's microcontroller; its **firmware** loads circuits into the FPGA, drives the FPGA's input and clock, and measures its outputs |
| **FPGA pins 26, 27, 35** | pin 26 = the circuit's input (driven by the RP2350), pin 27 = the circuit's output, pin 35 = the clock (driven by the RP2350). No design may drive 26 or 35 |
| **bitstream** | the 104,090-byte file that configures the FPGA; bgm writes circuits directly into its bits (`.asc` = its text form) |
| **IceStorm** | the open documentation and tools of the iCE40 bitstream format, used by bgm to write and read bitstreams |
| **logic tile, logic cell (LC), LUT** | the FPGA is a grid of tiles; a logic tile holds 8 logic cells; each has a 4-input look-up table (LUT, a programmable truth table) and an optional flip-flop (**register**) |
| **local track, span wire, net** | wires inside one tile; long wires across several tiles; a net is everything that is electrically one wire |
| **template** | the fixed part of a fabric layout (IO routes, long-wire paths, per-node wiring tables), computed once per mode and cached |
| **mode / fabric** | how a genome becomes a circuit: a fixed grid of simple nodes and a rule for reading the genome as their settings (`twoin`, `thompson`, …) |
| **genome, phenotype** | the bit string evolution changes; the circuit it stands for (nodes, inputs, truth tables, registers) |
| **pin gene** | 8 genome bits that choose which node drives the output pin |
| **core arm** | the standard setup of the digital suite: `twoin` 8×8, node inputs including own output and constant 0, pin gene |
| **output cone, core / dead / unconnected** | the cone = every node wired (directly or indirectly) to the output. *Core*: the output logically depends on it; *dead*: wired into the cone but without logical effect; *unconnected*: no wire to the output |
| **clocked / clockless** | with clockless circuits the registers are disabled and the FPGA gets no clock: circuits run free (oscillators) |
| **task, stimulus, held-out** | what a circuit must do; what its input sees; the separate stimulus, never used for selection, that decides whether a task is *solved* |
| **balanced accuracy** | the mean hit rate on target-1 and target-0 cycles (0.5 = chance, 1.0 = perfect) |
| **backend** | where circuits run: `sim` (the model), `clocked-digital-stream`, `timed-analog-measurement` (boards via iCEFARM) |
| **iCEFARM, worker, state** | the board server; its worker owns the boards and flashes each board with the firmware of the *state* a client reserves it in |
| **firmware families** | `timed-analog-measurement` (timed segments, edge counts, ADC), `clocked-digital-stream` (one input bit per clock cycle), `edge-counter-10ch`, `upstream-pulse-count` ([firmware](../../firmware/README.md)); formerly tone/tone2–tone4, stream/stream2/stream3, pulse_count_v2 |
| **VarMax** | variance maximisation: make the output voltage change as much as possible (iCEFARM's experiment) |
| **pulse count, oscillation** | evolve an oscillator at a target frequency; evolve steady oscillators of any frequency (for QD) |
| **QD, archive, descriptor, elite** | quality diversity: keep the best circuit for each kind of behaviour; the archive is a grid indexed by behaviour descriptors; an elite is the circuit kept in a cell |
| **ablation, knockout, sham** | knock out one part at a time and measure the change; a sham re-uploads the original to measure drift |
| **interleaved design** | every condition (the original twice, the knockouts) measured once per round in random order, so slow drift cancels |
| **edge rate, duty** | rising edges per millisecond of the output (its frequency); fraction of time high |
| **health check** | a known ring oscillator measured on a board after every hardware step (`tools/hardware_checks/health_check.py`) |
| **ZLP** | zero-length USB packet: ends a USB transfer that filled its last packet exactly; its loss caused the firmware hang (journal 28) |
| **die temperature** | the RP2350's internal sensor; its reading is contaminated by FPGA activity — never record or interpret it |

## Safety rules S1–S8
Defined in the [operations guide](../guide/operations.md) (binding): **S1** drive only after a verified load ·
**S2** weakest drive · **S3** firmware interlock · **S4** client verifier · **S5** the compiler owns the IO ·
**S6** the usual hardware rules · **S7** care with clockless loops · **S8** disarmed builds for failure tests.

## Hardware test stages H0–H14
The hardware tests in `tests/hw/` ([README](../../tests/hw/README.md)), numbered in the order they were introduced:

| Stage | What it checks |
|---|---|
| H0, H5 | board health check before and after |
| H1 | clocked-digital-stream, `twoin` 8×8: reference, constant and random circuits equal the model bit for bit |
| H2 | the same on the own/0 + pin-gene variant |
| H3 | the same on modes `zigzag` and `alt4` |
| H4 | timed-analog-measurement: Thompson-mode wire and constant control circuits |
| H6 | the multi-output probe (pins 27, 18, 9, 19) |
| H7 | every reference circuit and the evolved sequence detector equal the model on boards |
| H8 | the full fabric (22 × 30 tiles, wires across the RAM columns) |
| H9 | mode `thompson` on the clocked-digital-stream firmware |
| H10 | all 63 output routes of the pin gene |
| H11 | the analog tone task through `bgm run` |
| H12 | a pool of two boards |
| H13 | stopping and resuming a run on hardware |
| H14 | MAP-Elites on hardware |

## Milestones M1–M8 of bgm v1
From the [decision record](../decisions/0001-bgm-v1.md): **M1** package skeleton (packaging, CI, docs) · **M2** chip,
routing and phenotype core ported and tested · **M3** fabric modes · **M4** tasks, models, `sim` backend, reference
circuits · **M5** algorithms, scheduler, recorder, command line · **M6** hardware backends and hardware test stages ·
**M7** firmware: multi-output stream (and the temperature reading, since found invalid) · **M8** moving the research
code to `legacy/`.

## Decisions 1–24 (decision record 0001, bgm v1)
Cite them by number **and** title, e.g. "decision 14 (scheduling)". Details: [0001-bgm-v1](../decisions/0001-bgm-v1.md).

| # | Title | # | Title |
|---|---|---|---|
| 1 | repository layout | 13 | multi-board: pool or one population per board |
| 2 | package and command name `bgm` | 14 | scheduling: batch-synchronous, asynchronous only for QD |
| 3 | config format: YAML + validation | 15 | analog tone fitness: noise-aware |
| 4 | genome representation + common phenotype | 16 | simulation: verification + full `sim` backend |
| 5 | the five fabric modes | 17 | firmware scope |
| 6 | own-output / constant-0 node inputs | 18 | run data in `runs/<date>_<name>/` |
| 7 | output placement: fixed or pin gene | 19 | engineering: tests, CI, lint |
| 8 | the v1 tasks | 20 | documentation site |
| 9 | start state: zero start | 21 | licence: MIT |
| 10 | pulse counter: pin-only scoring on hardware | 22 | the live legacy runs |
| 11 | algorithms: DEAP GA family + pyribs QD | 23 | autonomy, including firmware |
| 12 | QD descriptors: registry + config | 24 | which boards bgm may use |

## Journal entries (docs/history)
Cite as "journal NN (short title)". Entries 00–18 come from the research phase before bgm; 19 onwards from bgm.

| # | Short title | # | Short title |
|---|---|---|---|
| [00](../history/00_START_HERE.md) | start here (state on 2026-12-01) | [16](../history/16_MODULAR_SYSTEM_DESIGN.md) | modular system design draft |
| [01](../history/01_ICE40_BITSTREAM_AND_TILES.md) | iCE40 bitstream and tiles | [17](../history/17_DIGITAL_TASK_PILOT_PLAN.md) | digital task pilot |
| [02](../history/02_GRAPH_TO_ASC_MAPPING.md) | graph → .asc mapping | [18](../history/18_QD_LIBRARY_RESEARCH.md) | QD libraries and DEAP |
| [03](../history/03_SPAN_ROUTING_AND_IO.md) | IO template and span routing | [19](../history/19_HOST_RAM_FAULT.md) | host memory fault |
| [04](../history/04_HARDWARE_AND_ICEFARM.md) | hardware and iCEFARM | [20](../history/20_BGM_HARDWARE_ROLLOUT.md) | bgm hardware rollout |
| [05](../history/05_FIRMWARE_V2.md) | firmware v2 (pulse_count_v2) | [21](../history/21_SUITE_ON_HARDWARE.md) | the task suite on hardware |
| [06](../history/06_RESULTS_LOG.md) | results log (research phase) | [22](../history/22_VARMAX_INPUT_FREE.md) | input-free variance maximisation |
| [07](../history/07_DECISIONS_AND_OPEN_QUESTIONS.md) | early decisions and open questions | [23](../history/23_ABLATION_VARMAX.md) | ablation of the VarMax circuit |
| [08](../history/08_FILE_INDEX.md) | file index (historical) | [24](../history/24_DIGITAL_VS_ANALOG_PROXY.md) | digital vs analog readout, cross-board |
| [09](../history/09_TONE_DISCRIMINATION_PLAN.md) | tone discrimination plan and safety rules | [25](../history/25_REP2_VARMAX_TEMP_ABLATION.md) | VarMax replicate and interleaved ablation |
| [10](../history/10_VARMAX_RESULTS_SURVEY.md) | VarMax results survey | [26](../history/26_PULSECOUNT_TASK.md) | pulse count and oscillation QD |
| [11](../history/11_DIGITAL_VS_ANALOG_READOUT.md) | digital vs analog readout (tone, simulation) | [27](../history/27_FIRMWARE_HANG_PLAN.md) | firmware hang: evidence and plan |
| [12](../history/12_DITHERING.md) | dithered readout | [28](../history/28_FIRMWARE_HANG_ROOT_CAUSE.md) | firmware hang: cause and fix |
| [13](../history/13_GRID_MODES.md) | grid modes | [29](../history/29_USB_FIX_ALL_FIRMWARES.md) | the USB fix in all firmwares |
| [14](../history/14_STAGE7_LOG.md) | first evolution, Thompson mode (stage 7) | [30](../history/30_FIRMWARE_AND_STATE_NAMES.md) | firmware and state names |
| [15](../history/15_TWO_INPUT_FULL_FABRIC.md) | two-input nodes, full fabric | | |
