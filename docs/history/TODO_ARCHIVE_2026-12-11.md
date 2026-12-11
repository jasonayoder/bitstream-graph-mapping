> **Archived 2026-12-11 (read-only).** Current status and roadmap: [`STATUS.md`](../../STATUS.md). Paths below are as they were then: the research code at the repo root and in `tone/` has since moved to `legacy/`.

# To-do: from graph -> .asc to tested hardware

Living list. Status: `[ ]` open, `[~]` in progress, `[x]` done, `[?]` waiting on a decision.
Hardware: 8 x pico2-ice (RP2350B + iCE40UP5K), on USB hubs, `/dev/ttyACM0-7`. Host: Ubuntu 22.04.

---

## 0. Decisions
- [x] **Board firmware:** it comes from iCEFARM. The iCEFARM worker and control services run on this
      machine (ports 8081/8080, started Nov 13) and manage all 8 boards. **Go through the iCEFARM
      client API (reserve one board); never open `/dev/ttyACM*` directly**, so we don't collide with
      the worker.
- [x] **Boards:** one, and only one (reserve exactly 1 device through iCEFARM).
- [x] **Clock:** whatever is easiest for now. That is the free-running 48 MHz clock the RP2350 drives
      into FPGA pin 35 (`glb_netwk_4`, the same net our compiler already uses).
  - [ ] Later: explore both options properly. Free-running (pulse counting, frequency measurement) vs
        RP2350-stepped single cycles (cycle-exact traces against simulation).
- [x] **Loops:** start with well-defined, registered digital logic (no combinational loops). Later,
      disable clocks and allow Thompson-style evolution (combinational and asynchronous loops, analog
      effects). The compiler's "no combinational loop" rule must become optional then.
- [x] **What "effective" means for a graph** (answered 2026-11-24):
  - A test should show three things: (a) the hardware **matches simulation** of the same graph,
    (b) the graph **implements a target function**, and (c) it is **placement-independent** (same
    graph in different tiles, same result). Board-to-board sameness is not a first goal.
  - Observability: **pulse counts first**, using the existing iCEFARM `pulsecount` state; no new firmware yet.
  - Inputs: **self-running circuits first** (clock only: counters, dividers, LFSRs).
  - Pass rule: **within a small tolerance** (e.g. 0.1%), because counting starts while the FPGA loads.
  - Later: multiple outputs, cycle-by-cycle traces, RP2350-driven inputs, and statistical comparisons
    (all need new firmware or a new iCEFARM state).
- [?] **I/O budget:** which RP2350 <-> FPGA pins for inputs and outputs, beyond the pulse-count output.

## 1. Reference documentation
- [x] Downloaded into `docs/` (2026-11-24); index in `docs/README.md`:
      - pico2-ice: docs site, Rev1 and Rev2 schematics, interactive BOMs, hardware repo, current pico-ice-sdk;
      - Lattice: 19 iCE40 UltraPlus documents (datasheet, configuration, technology library, oscillator,
        PLL, SPRAM, EBR, DSP, I2C/SPI, LED driver, checklist, pinouts, package drawings);
      - RP2350: datasheet, product brief, hardware design guide, C SDK, getting started;
      - bitstream: IceStorm docs and repo, `chipdb-5k.txt`.
- [ ] Extract the facts we depend on into `docs/NOTES.md`: FPGA package/pins on the pico2-ice, the
      RP2350 <-> FPGA connections, clock sources, how the FPGA is configured (SPI from the RP2350,
      flash, or DFU).

## 2. Hardware bring-up (read-only first, then one board)
- [x] Findings (2026-11-24):
  - iCEFARM states: `pulsecount` and `varmax`. Each flashes its own RP2350 firmware, which receives a
    bitstream over USB serial, loads it into FPGA CRAM, and reports a result.
  - The pulse-count firmware clocks the FPGA at 48 MHz (FPGA pin 35) and counts rising edges on RP2350
    GPIO 20 = **FPGA pin 27** for 1 s.
  - FPGA pin 27 = IO tile (18,31) `io_1`, directly above logic tile (18,30). A node in tile (18,30)
    can drive it through the IO tile's neighbour input, with no span wires.
  - FPGA pin 35 = IO tile (12,31) `io_1` -> `glb_netwk_4`.
- [x] **First milestone ("pulse-count path"): DONE on hardware 2026-11-24.** 15/15 evaluations within
      0.1% on board 0DD72323B12CBB01 (5 graphs x 3 runs; results in `PULSE_OFFLINE.md` and
      `build/pulse/hardware_results.jsonl`).
  - [x] Bitstream format: the firmware needs **exactly 104,090 bytes**, and the worker sends files
        unchanged. icepack gives 104,086 unless the `.asc` has a `.comment` section; an empty one adds
        the 4-byte block `ff 00 00 ff` (what nextpnr bitstreams contain). Our header matches iCEFARM's
        reference byte for byte. No other padding is needed.
  - [x] Deployed firmware (server 0.1.16) matches the source: its strings were checked; source only exists
        in the local repo (0.1.15). Client `icefarm==0.1.16` is installed in `.venv312` (Python 3.12 was
        already present).
  - [x] I/O template: pin 35 clock (IO tile 12,31, copied from the seed; same bits as iCEFARM's
        reference); pin 27 output (IO tile 18,31; PINTYPE/IoCtrl copied from the reference), driven from
        LC0 of tile (18,30) through `logic_op_bot_0` -> `local_g1_0` -> `D_OUT_0`. No span wires.
  - [x] 5 test bitstreams all pass offline: ring16 1.5 MHz, ring240 100 kHz, ring480 50 kHz,
        lfsr8 752,941.18/s, ring16_moved 1.5 MHz. Pin-level simulation matches the predictions exactly.
  - [x] Contention checker fix: entries with identical bit patterns in one tile are one switch (UltraPlus
        IO tiles list `span4_horz_r_N` / `span4_vert_b_N` aliases). iCEFARM's own bitstream had 3 such
        false positives.
  - [x] Hardware run: all within 0.1%, including 1.5 MHz (well above iCEFARM's 32 kHz examples).
  - [ ] **Measurement bias:** every error is negative, 0 to -0.1%. The firmware's window is
        `to_ms_since_boot()+1000` (999-1000 ms). Options:
        (a) compare ratios between circuits instead of absolute counts;
        (b) a microsecond-timed window or a fixed number of clock cycles (new firmware/state);
        (c) widen the pass band to [-0.1%, 0%] plus a few counts.
        Needed before exact-match tests or Thompson-style frequency fitness.
  - [x] Option A applied 2026-11-24: `pulse_run.py` passes if [-0.1%, 0%] of prediction, +/- 3 counts.
  - [~] Option C prepared, not deployed (`firmware/`, see `firmware/README.md`):
        - Docker toolchain reproduces the deployed pulse firmware byte for byte (except the build date);
        - `pulse_count_v2` builds cleanly: hardware-timed window, `window_us` reported, `W<us>` header
          for the window length, 10 GPIO channels counted together, output compatible with the
          existing parser.
  - [x] 2026-11-26: safety net (watchdog -> ROM USB bootloader) + 4 incremental stages built
        (`firmware/out/pulse_count_v2_s0..s3.uf2`); recovery test hook "H\n".
  - [x] Route A tooling (`firmware/route_a.py`: swap, run, always restore + checksum) and test sets
        (`firmware/make_fwtests.py` -> `build/fwtest/`).
  - [x] Route B overlay (`patches/icefarm_pulsecount_v2/`): APPLIED 2026-11-27; now worker image
        bmc/icefarm:v2-tone5 (pulsecount_v2 + tone with dithering). The stack runs from
        `~/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml`.
  - [x] Staged hardware trial (FIRMWARE_TEST_PLAN.md), board C47D0549D1C3DCA2, route A:
        - s0 safety net OK; **remote recovery proven** (32 watchdog -> bootloader -> re-flash cycles);
        - s1 exact window OK (±0.0005 %);
        - s3 returned 0 pulses -> isolation variants s2a, s2, s1w built; 5a s2a PASS; 5b s2 FAIL; 5c s1w PASS; root cause = FPGA loader needs a free PIO SM at base 0 on pio1/pio0;
          fixed layout s2c PASS 8/8 (10 channels); s2x negative control hung as predicted. 10-pin discovery: layout 2 (GPIO 20,22-30) 20/20, map in docs/03;
          s3e (full v2) 10/10, bundled in route B patch. Route B APPLIED 2026-11-27: pulsecount_v2 30/30.
          Batch 3 (multi-output, 5 designs x 10 pins) built + verified offline; hardware 100/100 (2026-11-27).
- [~] Tone-discrimination task (Thompson-style): plan in docs/09. Stage 0 done; stage 1 (clock control) passed on hardware
      2026-11-27. Fitness = Thompson eqn. 1. Open: tone pin (26 vs 20). Stage 2 (interlock on hardware) passed.
      Readout: B ii (analog wiring J3 at next site visit, docs/09 §11.1; firmware ready). Stages 1-3 passed (armed approved).
      Stages 4-5 passed (`tone` state live).
      Stage 6 passed (detector 0.9996, controls ~0).
      Dithered readout deployed (worker bmc/icefarm:v2-tone5) and client default (docs/12).
      Next: stage 7 evolution with the user's configuration.

## 3. Test harness (RP2350 <-> FPGA)
- [ ] Choose FPGA pins for N inputs, M outputs and the clock, from the schematic.
- [ ] RP2350 firmware: load a bitstream, set inputs, step the clock (or run it free), sample outputs,
      and report over USB serial.
- [ ] Host-side Python API: `load(bitstream)`, `set_inputs(v)`, `step(n)`, `read_outputs()`, and a
      batch mode that runs a whole vector sequence per call.
- [ ] Validate the harness with a conventional design (counter, shift register) built with yosys,
      comparing the hardware trace against simulation cycle by cycle.

## 4. Getting signals into and out of graph nodes
- [ ] **A fixed I/O template.** Pre-configured IO tiles, plus the clock, that every candidate shares,
      so the I/O bits never change between candidates.
- [ ] **Local I/O path (no spans).** Earlier chipdb results suggest that logic tiles in the top row
      (y=30) and bottom row (y=1) can read IO-pin inputs directly through their neighbour wires, and
      that IO tiles can read the LC outputs of the logic tile next to them. Confirm this, and decide
      whether graph inputs/outputs should be pinned to edge-row nodes.
- [x] **Span routing (2026-11-24, `span_route.py`, results in `ROUTING.md`):**
  - Every one of the 5,280 LCs can reach every RP2350-shared FPGA pin (27, 18, 19, 20, 21, 23, 25, 26,
    9, 11) in 2-10 switches (median 7).
  - 4 pin-27 demos (a ring in island 1, island 3, the centre and the corner): **PASS on hardware**
    2026-11-24, 12/12 within band on board C47D0549D1C3DCA2 (current firmware).
  - Discovery design: 10 rings routed to 10 pins at the same time with no collisions; each simulates at
    its own frequency. Measuring it needs the v2 firmware; it would also confirm the GPIO <-> FPGA pin
    map (schematic text vs pinout diagram disagree).
  - Database quirk: some IO-tile switches appear under two names with identical bits. Checks now treat
    identical bits as one switch.
  - Hardware safety: only drive FPGA pins whose RP2350 GPIO is an input. GPIO 21 drives FPGA pin 35
    (clock); never route an output there. GPIO 22 <-> FPGA pin 20 must stay an RP2350 input
    (the SDK names GPIO 22 "GPOUT clock").
- [ ] **Span routing from any LC to one output pin.** Original investigation items:
  - [ ] Build the routing graph from the IceStorm chipdb: LC output -> span driver -> span-to-span
        switches -> IO tile input. Find a path with BFS for any source LC.
  - [ ] Check whether it really is collision-free when the graph uses no spans. Points to check:
    - [ ] Span switch bits are shared multi-bit patterns, so setting one may turn on another. Verify
          with the database matching that only the intended switches are on.
    - [ ] Switch bits sit in the same tiles as graph bits. Bit positions are disjoint (every bit has
          one function), but confirm this per tile after writing.
    - [ ] Spans pass through RAM, DSP and IO tiles. Check that their switches there are not shared
          with anything we use.
    - [ ] Run net-level contention checks, decompile, and simulate the full path with `icebox_vlog`.
  - [ ] Coverage: can every one of the 5,280 LCs reach some output pin? How long are the paths?
  - [ ] Later: several outputs at once, where span collisions become possible and need a real router.
- [ ] Input injection: route from an input pin to any chosen LC input (the reverse direction).

## 4b. Grid-mode genomes (docs/13)
- [x] Routability of 1-input, 2-input (per-node pair), 4-input alternating, 4-input skewed: chip-table check (2026-11-29).
- [x] Regions (center / full), folded torus, RAM-gap spans (multi-hop), zigzag 4-input layout: chip-table check, all OK (2026-11-29, `grid_study.py matrix`).
- [x] Mode 5 Thompson cell (5 LCs/tile, pass-through): local + gap + flat-torus span routing, all sizes tested OK (2026-11-29, `grid_study.py thompson`).
- [x] Stage 7 configuration decided (2026-11-29, docs/07).
- [x] DEAP installed; Thompson-cell template + I/O; offline checks; DEAP loop; pilot; overnight run r1 (2026-11-30, docs/14).
- [ ] User decision: fitness fix (noise-aware / dead-band / ...), sequence counterbalancing, then run r2.
- [~] RP2350 temperature: in stream2 (applied); tone firmware: open. matplotlib installed (`.[plot]`).
- [x] Mode 1 (2-input full fabric): template + offline checks PASS (docs/15).
- [x] Mode 1 hardware stages H0-H5 PASS on board C 0DD72323B12CBB01 (2026-12-01, docs/15).
- [ ] Modular configurable system: design draft docs/16 (user to be closely involved; Q1-Q20).
- [x] Diversity metrics for r2c/r2n (tone/diversity.py, in the 6-hourly check-in).
- [x] r2c re-tested on board C: top genomes do not discriminate there.
- [x] r2c deciding test on board A: sign-random large variance, not discrimination (2026-12-01).
- [x] Digital pilot P1 template + P1v offline checks, P2 stream firmware, P3 image built, P4/P5 scripts (docs/17).
- [x] Digital pilot: image applied, r2c/r2n resumed, S0-S5 PASS on board D, run d8a started (2026-12-01).
- [x] pyribs 0.12.2 installed; DEAP+pyribs connector + tests (20 pass) + F1 fabric check PASS (docs/18).
- [x] H1 hardware smoke of the QD connector PASS on board C (2026-12-02).
- [x] bgm decisions recorded (docs/decisions/0001-bgm-v1.md).
- [x] M1 skeleton: pyproject, MIT, package tree, CLI, ruff, pytest marks, CI + Pages workflows, mkdocs, docs restructure (history/, decisions/, guide/, reference/), refs/ out of docs.
- [ ] **Host RAM fault (2026-12-02):** user: memtest86+ + replace the failing module; then `tools/memchk.py 12` = 0, health checks, decide which runs restart (docs/history/19). After a reboot: `tools/icefarm_up.sh --go`.
- [x] M2 chip/route/phenotype core: chip, route, pack, phenotype model, verifier (14 slow tests vs legacy + variants).
- [x] M3 modes: `twoin` (own/0, pin gene, full fabric), `thompson` (= legacy), `onein`, `zigzag`, `alt4` (one island, dead-end). Later: torus/folded layouts and RAM crossings for the 4-input modes.
- [x] M4 tasks: digital suite + analog tone task + sim backend; references: delay line, seq-detect (≤ 7), pulse counter (k ≤ 4, own input), debounce m = 2 (own input) and m = 3, tone-discrim T = 2/4/8. Open: debounce m ≥ 4, tone-discrim T = 16.
- [x] M5: GA family + QD + recorder + runner + CLI (`run/resume/validate/report/list/info`); pool/per-board. Open (optional): async QD scheduling.
- [~] M6: stream/tone backends + fake-client tests + hardware stages written (tests/hw); running them waits for the RAM fix.
- [~] M7: stream2 firmware (multi-output `outs=`, `temp_c`) built + host/offline tests; image bmc/icefarm:v2-tone5-stream2 built, NOT applied (patches/icefarm_stream2/APPLY.md); H6 waits for the RAM fix.
- [x] M6 hardware stages H0–H14 and M7 (stream2 applied, H6) — done 2026-12-03 (docs/history/20).
- [ ] M8: legacy move to `legacy/` + reproduce a legacy result with bgm — after the user decides on r2c/r2n/d8a.
- [ ] Enable CI + Pages: needs a token with `workflow` (and Pages) scope; then move `ci/github-workflows/*.yml` to `.github/workflows/`.
- [x] Hardware check of the evolved seq-detect 1101 genome: 0.974 on hardware = sim (2026-12-03).
- [x] Oscillation policy option (`oscillation: {policy: penalize, value: …}`, sim). Settled genomes: hardware = model (718/718).
- [x] Re-test oscillating elites on hardware: seq10 elites repeatable 3× on C and = on E (2026-12-03). Larger sample / other tasks: open.
- [x] (2026-12-05: board I 28D025075881B72E added, ADC1 check PASS) Add the analog-wired 9th board to iCEFARM (user, 2026-12-05): meter checks (27–~1 ≈ 0 Ω; 27–26, ~1–G, 26/~1–shell open), plug in, worker flashes default firmware; then add its serial to `tools/icefarm_up.sh` (SERIALS, the 8-board counts) and docs/index Boards, and run the ADC1 readout check (const0 ≈ 0 mV, const1 ≈ 3300 mV, toggle ≈ 1650 mV; before wiring ~44 mV noise).
- [x] Input-free clockless VarMax (tone2 firmware, board I), ablation tool (auto pipeline, generic adapters), digital-vs-analog proxy study, cross-board study on 9 boards (2026-12-05 … 07; docs/history/22–24).
- [ ] After the 2026-12-07 reboot: `tools/icefarm_up.sh --go --health` (9 boards); memtest86+ if possible; `tools/memchk.py 12`.
- [ ] Board C runs oscillators at ~0.23× the speed of the others and is noisier: find out why (supply, temperature, chip) before timing-sensitive runs on it.
- [ ] VarMax fitness is an aliasing comb against 10 kS/s (history/24): decide on a better fitness (variance at several rates / edge-rate band) — user decision.
- [ ] Ablation follow-ups: pairs of knockouts; Thompson-mode and analog-tone adapters tested on hardware (unit-tested only); calibrate the edge counter above 24 MHz.
- [ ] Report iCEFARM issues upstream: `ControlDatabase.extend` returns only the first row; VarMax (`variance`) state hangs after one bitstream and leaves the board in `flashing_default`; RP2040 pico-ice boards are grabbed and marked broken.
- [ ] Multi-seed hardware vs sim comparison (one seed each so far: seq10 hw 0.837, sim 0.942).
- [ ] d8a: stopped at gen 119 (best 0.517) by the RAM fault; restart or replace with a bgm run (user decision).
- [x] Git: repo pushed to github.com/jasonayoder/bitstream-graph-mapping-claude (2026-12-01).
- [ ] Merge tone/evolve_grid.py into evolve.py when r2c/r2n are restarted.
- [ ] Order integrator parts (docs/09 §11.1b) for the next site visit; wire board C47D0549D1C3DCA2 (§11.1).
- [ ] (old) User decisions: region and M x N per experiment, edge mode (dead-end constant per side), I/O placement, algorithm. (Zigzag chosen over skew 2026-11-29.)
- [ ] Template generator per mode; compile → decompile → simulate at full density.
- [ ] Combinational-loop support in the checks before clockless runs.

## 5. Evaluating graphs on hardware
- [x] Batch 2 (2026-11-26, `batch2.py`, `BATCH2.md`): 21 graphs, 63/63 on hardware. Modulo-N counters,
      21 ns pulses, AND/OR/XOR/NAND, mutation pairs, LFSR5s, random graphs, placement sweep;
      rates up to 24 MHz.
- [ ] Define test protocols: input vector sequences, cycles per test, and how outputs are compared.
- [ ] Reference check: the same graph through graph_asc simulation vs the hardware trace.
- [ ] Repeatability: same bitstream on all 8 boards, repeated runs, and board-to-board differences.
- [ ] Known-function graphs (counter, LFSR, adder) compiled through graph_asc, as positive controls.
- [ ] Throughput: how many candidates per second we can load and evaluate (bitstream load time
      dominates?).

## 6. Done so far
- [x] Tile bit anatomy, and a local-only genome with no collisions (tile_anatomy.py).
- [x] Graph -> .asc compiler and .asc -> graph decompiler (graph_asc.py).
- [x] Full-fabric stress test: 5,280 nodes, up to 21,120 edges, 8 checks pass (full_fabric_test.py).
- [x] Analysis of rejected edges: 308 of 309 were track capacity (analyze_rejections.py).
- [x] Three slide decks (slides/, slides2/, slides3/).
