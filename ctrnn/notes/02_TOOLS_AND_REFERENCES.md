# Tools and references for the CTRNN work (set up 2026-12-10)

Everything here was done offline. Nothing was installed system-wide, no board was touched, and the only files
outside `ctrnn/` that were read are the `bgm` package, `refs/` and `~/Desktop/VIVUM/nextpnr` (source, read only).

## 1. Reference code: Randall Beer's Evolutionary Agents (user decision D1, 2026-12-10)
- Source: https://rdbeer.pages.iu.edu/ → Software → "Evolutionary Agents" v1.2 (5/16/17). Files used: `CTRNN.h`,
  `CTRNN.cpp`, `VectorMatrix.h`, `random.h`, `random.cpp` (the CTRNN class), `SimpleCTRNNMain.cpp` (two-neuron
  oscillator example), `cpg.ns` (five-neuron walking pattern generator), `CTRNNDoc.pdf`. Also fetched for later:
  `TSearch.*`, `SearchDoc.pdf`, `LeggedAgent.*`, `SimpleWalkingMain.cpp`, `ReleaseNotes.txt`.
- The files carry no licence statement, so they are **not in git**. `tools/fetch_refs.sh` downloads them to
  `ctrnn/refs/beer/EvolutionaryAgents/` (ignored by the repository's `refs/` rule) and checks them against
  `tools/refs.sha256`.
- `tools/build_ref.sh` compiles Beer's class unchanged with our small driver `ref/beer_run.cpp` into
  `build/ref/beer_run` (exact sigmoid) and `build/ref/beer_run_fast` (his `FAST_SIGMOID` table).
  `beer_run NET.ns DT STEPS euler|rk4 Y0…` prints states and outputs for every step.
- `nets/beer2_osc.ns` is the two-neuron oscillator of `SimpleCTRNNMain.cpp` in Beer's file format (biases −2.75,
  −1.75; weights 1→1 4.5, 1→2 −1, 2→1 1, 2→2 4.5; time constants and gains 1).

## 2. Tools
| Tool | Version, location | Use | Notes |
|---|---|---|---|
| yosys | 0.25+1, `/usr/local/bin` | synthesis; CXXRTL simulation | has `synth_ice40 -dsp -spram` |
| nextpnr-ice40 | built 2026-12-10, `ctrnn/build/tools/nextpnr-ice40` | place and route | **the tool to use**: its bitstreams pass both safety checks (note 04) |
| arachne-pnr | 0.1+328, `/usr/local/bin` | – | builds the probes, but its bitstreams fail the firmware header check (note 04): not used |
| icepack, iceunpack, icebox_*, icetime | `/usr/local/bin` | pack, decode, timing | `icetime` aborts on `set_io -nowarn` lines in a `.pcf`; it reports the worst path including output pads |
| g++ | 11.4 | reference runner, CXXRTL test benches | |
| Python | `.venv312` of the repository (3.12, pytest, ruff) | model, tests, studies | used as it is; nothing added to it |
| Verilog simulator (Icarus, Verilator) | **not installed** | – | see §4 |
| Broccoli Loom/Bok | v0.16.1 in container image `ctrnn-bok:0.16.1` | evaluation only | see note 04 §7 |

## 3. nextpnr rebuild (user approval D8a, 2026-12-10)
The old binary in `~/Desktop/VIVUM/nextpnr/build` was linked against libboost 1.71; the host has 1.74. Rebuilt from
that same source tree (git `7e68bea8`, 2025-07-29) without changing anything in `VIVUM`:
```bash
rsync -a --exclude /build --exclude /CMakeCache.txt --exclude /CMakeFiles --exclude .git \
      ~/Desktop/VIVUM/nextpnr/ ctrnn/build/nextpnr-src/
cmake -S ctrnn/build/nextpnr-src -B ctrnn/build/nextpnr -DARCH=ice40 -DICE40_DEVICES=5k \
      -DICESTORM_INSTALL_PREFIX=/usr/local -DBUILD_PYTHON=OFF -DBUILD_GUI=OFF -DBUILD_TESTS=OFF \
      -DUSE_IPO=OFF -DCMAKE_BUILD_TYPE=Release
nice -n 19 make -C ctrnn/build/nextpnr -j2 nextpnr-ice40        # about 15 minutes at low priority
```
Only the binary was kept (`ctrnn/build/tools/nextpnr-ice40`, 145 MB, with `nextpnr-configure.log`); the 1 GB
build tree was deleted. `ctrnn/build/` is not in git, so a fresh clone repeats these commands. Built for the UP5K
only and without the Python scripting interface. Its `--version` prints `5b95261`, which is this repository's
commit at build time (the source copy sat inside this repository), not a nextpnr version.

## 4. Verilog simulator: not installed, and not needed yet
- The account has no password-less `sudo`, so `apt` is not available to the agent.
- yosys' own CXXRTL back end with the yosys iCE40 cell models simulates the block RAM and the DSP block correctly
  (note 04 §4). That covers register-level simulation for now.
- If Icarus Verilog or Verilator is wanted later (for cocotb-style tests such as Broccoli's PUFFS), the simplest
  route is one command run by the user: `sudo apt install iverilog verilator`
  (https://packages.ubuntu.com/jammy/iverilog, https://packages.ubuntu.com/jammy/verilator). Alternatives without
  `sudo`: a source build of https://github.com/steveicarus/iverilog into `ctrnn/build/tools` (also needs GNU gperf,
  https://www.gnu.org/software/gperf/), or a container like the one used for Bok.

## 5. How to run things
```bash
cd ~/Desktop/bitstream-mapping-claude
ctrnn/tools/fetch_refs.sh && ctrnn/tools/build_ref.sh           # reference files and runner
cd ctrnn && ../.venv312/bin/python -m pytest -q                 # 19 tests (model, port of Beer's code, probes)
../.venv312/bin/python tools/format_study.py --json build/study/format_study.json   # note 03 tables
tools/probe_flow.sh probe_mac16                                 # synthesis, both P&R tools, pack, timing
tools/sim_stream.sh probe_mac16 0101…                           # CXXRTL simulation, one input bit per cycle
../.venv312/bin/python tools/bram_map.py build/probes/probe_ebr_rom/nextpnr_full.asc  # note 04 §5
```
Tests that need the reference files or the compiled runner skip themselves when those are missing.
