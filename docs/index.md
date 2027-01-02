# bitstream-graph-mapping (bgm)

Evolvable hardware on **Lattice iCE40UP5K** FPGAs (pico2-ice boards on iCEFARM). Circuits are compiled **directly to
bitstream bits** (no yosys/nextpnr), so genome changes become small, predictable bit changes, and evolution can use the
physics of the chip. The package is **`bgm`** (`src/bgm/`); its design decisions are in [decisions/0001](decisions/0001-bgm-v1.md).

**Current state and roadmap:** [`STATUS.md`](../STATUS.md) (repository root) — the only status page.
**The local lab** (host, boards, iCEFARM images, start-up, recovery): [`lab/yatima/`](../lab/yatima/README.md).
**CI:** GitHub Actions (fast tests on every push, slow offline tests nightly, strict docs build) — see the repository README.

## Start here
| If you want to … | Read |
|---|---|
| **learn the ideas first (students start here)** | **[Learn](learn/index.md)**: illustrated pages from FPGA basics and Thompson's experiments to fabric modes, tasks, fitness and quality diversity |
| run something now | [Getting started](guide/getting-started.md), then the [examples](../examples/README.md) |
| configure runs (modes, tasks, algorithms, backends, descriptors) | [Using bgm](guide/using-bgm.md) |
| understand the package | [Architecture](reference/architecture.md), [decisions/0001](decisions/0001-bgm-v1.md) |
| wire an analog readout (ADC channels, parts, procedure) | [Analog readout wiring](reference/analog-wiring.md) |
| contribute (rules for READMEs, file headers, docstrings, results; what to update when something changes) | [Development rules](guide/contributing.md), [change map](guide/change-map.md) |
| use the boards safely | [Operations & safety](guide/operations.md) (binding rules), then the [lab README](../lab/yatima/README.md) |
| understand how bitstreams, tiles and routing work | journal [01](history/01_ICE40_BITSTREAM_AND_TILES.md)–[03](history/03_SPAN_ROUTING_AND_IO.md) (reference material) |
| follow the research | the journal below, newest last; results are indexed in [`results/`](../results/README.md) |

## The research journal (`history/`)
Numbered, dated entries; each one records what was done, the numbers and what is established vs. hypothesis. Paths
quoted in entries before 2026-12-11 refer to the old layout (research code at the repo root and in `tone/` — now in
`legacy/`; `patches/` — now `lab/yatima/icefarm/`; `tools/icefarm_up.sh` — now `lab/yatima/icefarm_up.sh`).

| Entries | Topic |
|---|---|
| 00–08 | start, bitstream and tiles, graph → .asc, span routing, hardware + iCEFARM, firmware v2, results log, decisions, file index (historical) |
| 09–15 | Thompson tone discrimination, VarMax survey, readouts, dithering, grid modes, Thompson-cell runs, two-input full fabric |
| 16–21 | modular design → bgm, digital task pilot, QD libraries, host RAM fault, bgm on hardware, task suite on hardware |
| 22–24 | input-free VarMax, ablation, digital vs analog readout and cross-board study |
| 25–26 | VarMax replicate, (contaminated) temperature, interleaved knockouts; pulse-count task and oscillation QD |
| 27 | firmware hang during long measurements: evidence, reproduction (it follows two specific circuits), next tests |
| 28 | firmware hang explained: result-line length L ≡ 116 mod 128 loses the last 64 bytes (ready line); fix candidate |
| 29 | the USB output fix in all bgm firmwares (tone4, stream3, pulse_count_v2 s3f): verified, deployed; upstream reports |
| 30 | firmware and worker states renamed after what they do: timed-analog-measurement, clocked-digital-stream, edge-counter-10ch |
| 31 | patch uploads (digital default, analog option), block-RAM layout and run-time writes, the RP2350-only loop, parallel compiling, the USB receive fix |
| 32 | node probe: the signal at each node of the two VarMax circuits and how much the reading wire changes them |
| 33 | the slow-oscillator search: pilot, pure random baseline of the map, hand-built rings of 1–64 nodes (steady floor ~4 MHz on the 8×8 fabric), hand-built dividers (exact ÷2, as steady as the ring) |
| 34 | seed pools for the slow-oscillator map: seven overnight arms against pure random sampling (2–3× the coverage; long loops only from designed seeds); the slow steady candidates re-measured: none steady |
| 35 | seed generators: ten ways of building starting circuits from scratch, no search, against random genomes (loops with varied logic: 2× the coverage; clean loops stall) |
| 36 | the 4-day QD study of the slow-oscillator map: a gate_loops start doubles what MAP-Elites fills (68 % after 12 h), but only the fast third of a map's elites is confirmed on re-measurement, and slow elites do not carry over to another board |
| 37 | pulse-decay test (Phase 0 of the mortal-computing project): a pulse in an unclocked ring shrinks or grows by a fixed amount per stage and never persists; the direction depends on the placement |
| 38 | steady sub-100 kHz oscillators on the full 22 × 30 fabric: a hand-built divider chain gives them on every board; evolution with a confirmed map keeps seeded dividers but finds none below 100 kHz |
| 39 | pulse decay, Phase 1: a ring with switchable long-wire detours tunes a pulse's lifetime from 2 laps to millions; near balance pulses hold their width, and the balance depends on the chip and on neighbouring activity |
| 40 | reservoir computing in unclocked logic: the XOR time-delay node of Haynes et al. 2015 reproduced on the iCE40 (consistency window, word classification), the rise/fall asymmetry as a fading knob, and a reservoir with the echo state property that remembers nine bits of a 48 Mbit/s input and computes XOR of earlier bits |
| 41 | reservoir benchmarks on board C: the capture fault found (a timing failure the place-and-route tool hid) and fixed; random recurrent XOR networks are poor; processing capacity by order as the yardstick; an aligned 197-table network reaches 62 of 162 and does parity of three to five bits |
| 42 | searching over the wiring of a reservoir, judged on the chip: mutation and selection take 24-node Boolean networks from a processing capacity of 1.6–7.3 (random) to 19.6 of 24 in three hours on board C |
| 43 | the pulse ring's drift is caused by use but not through the temperature: heavily used boards drift for 48 hours and warm by 1.3–1.9 °C in half an hour, lightly used boards stay; the balance's temperature coefficient (+0.2 per °C) explains only the first part; a valid way to read the on-board thermometer |
| 44 | two more reservoir searches on board C (a second seed: 20.8 of 24; 48 nodes: 30.9 of 48, a recurrent kind of network) and the tools for the next steps on the chip for the first time: one real fault found and fixed in the board runner, and a second generation of the configurable one-bitstream reservoir that carries a copied signal through all 24 nodes (the first lost it after about 15, because eight lookup tables in a row all pass a rising edge more slowly than a falling one) |
| 45 | a search judged by a task and a search without the toolchain, both on board C: six hours of mutation and selection bring a 48-node equaliser from 35–74 % symbol errors to 3.4 % — still eight times the error of plain delay lines, which the search was assembling bit by bit (slowly, because the links take longer than one input bit, found on 2027-01-02); searches over the configurations of one bitstream reach 18.4 and 16.7 of 24 on the two configurable bitstreams (built networks: 19.6, 20.8), and the one with the better wires did not win |
| 46 | a night on board C: a map of 24-node reservoirs by memory and nonlinear processing (90 combinations; the two grow together up to a memory of about three bits, beyond it one costs the other, totals 17–18 of 24), and a second pair of searches on the two configurable bitstreams (16.2 and 14.1 of 24: the first generation ahead again), whose winners lose between nothing and 57 % when moved to the other bitstream — networks are fitted to the delays of the cells they were found on |

The planning checklist used until 2026-12-11 is archived as [TODO_ARCHIVE_2026-12-11](history/TODO_ARCHIVE_2026-12-11.md).

## Repository map
| Area | Location |
|---|---|
| Package / configs / examples | `src/bgm/`, `configs/` (research runs), `examples/` (worked examples) |
| Tests | `tests/unit` (fast), `tests/slow` (offline equivalence + verification), `tests/hw` (hardware stages) |
| Tools | `tools/` ([index](../tools/README.md)) |
| Firmware | `firmware/` (tone, tone2, tone3, stream, stream2, pulse count; build scripts; board health check) |
| Lab | `lab/yatima/` (boards.yaml, iCEFARM images, start-up script and guide) |
| Run data | `runs/` (bgm, not in git), `build/` (legacy, not in git); kept summaries in `results/` |
| Legacy research code | archived: branch `archive/legacy`, tag [`legacy-final`](https://github.com/jasonayoder/bitstream-graph-mapping/tree/legacy-final/legacy) (`bgm` reproduces it bit for bit) |
| Presentations | `presentations/` (slide decks, figure scripts) |
| CTRNN compiler (separate work) | `ctrnn/` — start at `ctrnn/README.md`; its notes and code stay in that folder |
