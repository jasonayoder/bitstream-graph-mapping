# CTRNN compiler: review, resource budget, questions and tests before any code

Date: 2026-12-09. **Status when written: planning only.** Update 2026-12-10: the user answered the decisions (§6)
and the offline tests T0.1–T0.7 are done (notes 02–04). Still nothing has run on hardware.
All CTRNN notes and code live in this `ctrnn/` folder (user, 2026-12-09; see `ctrnn/README.md`). Paths below are
relative to the repository root unless they start with `~`; "history NN" means `docs/history/NN_…` of the bgm docs.
Sources read: this repository's docs and firmware, the Lattice notes in `refs/lattice-ice40up5k/`, IceStorm
(`refs/bitstream/`), the pico-ice-sdk (`refs/pico2-ice/`), the user's CTRNN code
(`~/Desktop/EASy/rl_ctrnn/ctrnn_bio_rl/src/ctrnn/`), and the Broccoli Micro repositories
(github.com/broccolimicro, read from temporary shallow clones; nothing installed).

Each statement below is marked **fact** (checked in a document, a source file or an existing bitstream),
**estimate** (arithmetic on facts) or **hypothesis** (to be tested).

## Goal (user, 2026-12-09)
A hardware-aware compiler: a CTRNN description (inputs, outputs, number of nodes, internal connectivity) becomes a
running circuit on the iCE40UP5K of a pico2-ice. Weights, biases and time constants must be quick to change (no
synthesis, ideally no reconfiguration). Built from very small, fully verified components. First question: the most
efficient use of the chip (DSP blocks for the matrix product, block RAM as the size limit).

## 1. Headline findings

### 1.1 Block RAM and reconfiguration: what the documents say
- **Fact.** EBR (block RAM) contents survive a reconfiguration when the new image does not pre-load them: "EBR
  contents are preserved (write protected) during configuration ... data can be passed between multiple iCE40
  configurations by leaving it in an EBR block and then skipping pre-loading" (FPGA-TN-02002 §3.6.3).
- **Fact.** No document describes writing EBR through the configuration port while the design keeps running. Every
  configuration starts with a CRESET_B pulse, the device clears its configuration memory (wait ≥ 1,200 µs), and the
  whole image must be sent without interruption (FPGA-TN-02001 §13.2).
- **Fact.** To the design, an EBR is an ordinary two-port RAM with its own write port (WADDR, WDATA, MASK, WE,
  WCLK). Logic in the design can rewrite parameters at run time with no reconfiguration. This is the supported
  route to rapid adjustment.
- **Fact** (checked with `iceunpack -vv` on `build/tone/tone_const1.bin`). Every 104,090-byte image already
  carries the contents of all 30 EBRs: four CRAM banks in bytes 28–88,632, then the BRAM section from byte 88,633
  up to the CRC. The size does not depend on the contents. Parameters can therefore also be changed by overwriting
  bytes in the `.bin` and fixing the CRC-16: no yosys, no place-and-route, one ordinary load.

This gives three ways to change parameters:

| Path | How parameters change | Needs | Cost per change |
|---|---|---|---|
| **A. Bitstream patch** | overwrite BRAM bytes in the `.bin`, fix the CRC, load | nothing new (stream2 firmware as it is) | one full load. Today 1.2–1.6 s per evaluation end to end (history 06, 17); the load itself looks like a few tenths of a second, the rest was a 1 s counting window or host-side compile and S4 decode. Breakdown not measured yet |
| **B. Loader in the design** | the RP2350 shifts address + data into a small loader that drives the EBR write port | the loader (fabric) and firmware that keeps the FPGA configured between commands (a new firmware state) | **estimate:** milliseconds (N = 10: 120 words × ~28 bits ≈ 3,400 clock cycles) |
| **C. On-chip learning** | the design rewrites its own weights (e.g. the RL-CTRNN rule) | B first | every step |

### 1.2 Capacity: memory sets the size, not multipliers or speed
One time-multiplexed DSP block does every multiply of a 16-neuron network 150,000 times per second at 48 MHz
(estimate), while 30 EBRs hold at most about 80 × 80 sixteen-bit weights. Table in §4.3.

### 1.3 The stream2 firmware is already a cycle-exact test bench
**Fact.** `stream2` gives a stepped clock (125 kHz–1 MHz), one input bit per cycle on FPGA pin 26, up to nine
output pins sampled per cycle, up to 16,384 cycles per stream, and a zero start; hardware equalled the model bit for
bit on 718/718 settling genomes (history 20). A tiny component wrapped in a serial shell (shift operands in, shift the
result out) can be compared bit-exactly with a Python model on hardware, with no new firmware.

### 1.4 Gaps: things this project has not done yet
- **Fact.** bgm compiles LUT/flip-flop fabric only. RAM, DSP and IPCON tiles were treated as obstacles; their bits
  are in IceStorm's database (`dsp_config_db`, `spram_db`, RAM tile tables) but untested by us.
- **Fact.** `icebox_vlog` decodes EBRs into `SB_RAM40_4K` cells but emits no `SB_MAC16` or SPRAM cells (its DSP
  section only prints tracing assigns, marked TODO). The project's read-back-and-simulate check cannot cover the DSP.
  DSP behaviour has to be established before place-and-route (yosys cell model) and on hardware.
- **Fact.** Tools on this host: yosys 0.25 (`synth_ice40 -dsp -spram`), arachne-pnr (its binary contains
  `SB_MAC16`, `SB_SPRAM256KA`; never tried by us for these), icepack, icetime, icebram. `nextpnr-ice40` is broken
  (built for libboost 1.71, the host has 1.74). No Verilog simulator (no iverilog, no verilator); yosys `sim` and
  CXXRTL with g++ are available.
- **Fact.** The safety checks were written for fabric designs. S3 compares the first 64 bytes with a reference:
  28 header bytes plus the first 36 bytes of CRAM bank 0. S4 needs `icebox_vlog` to decode the file and allows only
  pins 35 and 26 as inputs and the nine stream2 pins as outputs. A tool-built design must be shown to pass both.

## 2. What we have (short review)
- **Boards.** Nine pico2-ice (RP2350B + iCE40UP5K-SG48), used only through iCEFARM; board I is analog-wired; board
  C runs free oscillators about 4× slower. Rules: `docs/guide/operations.md` (never drive FPGA pins 26 or 35; health
  check after every hardware step; firmware and image changes need the user's go-ahead).
- **RP2350 ↔ FPGA signals** (measured, history 03): clock GPIO 21 → pin 35; GPIO 24 → pin 26 (the one RP-driven data
  pin); nine FPGA → RP pins 27, 18, 19, 20, 21, 23, 25, 9, 11; configuration SPI on GPIO 4–7 with CRESET 31 and
  CDONE 40. The configuration SPI bus is shared with the board's flash (select = FPGA pin 16) and SRAM (pin 37),
  so it is not a free data channel after configuration without extra care.
- **Firmware states.** `pulsecount_v2` and `tone` (free-running 48 MHz clock), `stream`/`stream2` (stepped clock).
  Every stream currently follows a bitstream upload: one stream per configuration.
- **Bitstream knowledge** (history 01–03). Logic tiles are fully mapped (LUT bits, input muxes, local tracks, spans,
  column buffers); the IO template and routes to all ten shared pins are verified; `.asc` ⇄ `.bin` layout and CRC
  are known. New for this work: `.ram_data` sections (EBR contents), RAM tile configuration, DSP and IPCON tiles.

## 3. Chip resources (facts)
| Resource | Amount | Location (tiles) | Key facts | Source |
|---|---|---|---|---|
| Logic cells | 5,280 | 660 logic tiles, three islands x 1–5, 7–18, 20–24 | 16-bit adder 100 MHz, 64-bit counter 40 MHz (worst case) | DS-02008 Tables 2.1, 4.16 |
| EBR (block RAM) | 30 × 4,096 bits = 122,880 bits | columns x = 6 and x = 19, 15 each (y = 1…29, two tiles tall) | 256×16, 512×8, 1024×4 or 2048×2; separate read and write ports and clocks; bit write mask only in 256×16; registered read, RDATA undefined until the first read after configuration; pre-load from the bitstream; 150 MHz | DS §3.1.5, TN-02002 §3 |
| SPRAM | 4 × 16K × 16 = 1,048,576 bits | bottom-left and bottom-right (IPCON tiles x = 0 and x = 25, y = 1–4), two per side | single port; nibble write mask; **no pre-load at configuration**; 70 MHz | DS §3.1.6, Table 4.18 |
| DSP (SB_MAC16) | 8 | (0,5) (0,10) (0,15) (0,23) and (25,5) (25,10) (25,15) (25,23), four tiles tall | 16×16 → 32-bit product; 32-bit accumulator with load, add/subtract, hold; optional input, pipeline and output registers; A and B signedness set separately; carry cascade; 50 MHz for the signed 16×16 with the pipeline register bypassed. IceStorm lists different config-bit positions for the block at (0,15) | DS §3.1.7, Table 4.17; TN-02007; `icebox.py` |
| Clocks | 48 MHz and 10 kHz oscillators, 1 PLL, 8 global nets | HFOSC (0,31), LFOSC (25,31), PLL (12,31) | the RP2350 also supplies 48 MHz or a stepped clock on pin 35 | chipdb, history 04 |
| Hard SPI / I2C | 2 + 2 | corners | not needed at first | chipdb |
| Configuration | 104,090-byte image | – | SPI slave 1–25 MHz, so ≥ 33 ms for the bits plus the clear time | TN-02001 §13.2 |

The DSP blocks sit on the left and right edges and the EBR columns next to them (x = 6 beside x = 0, x = 19 beside
x = 25): a natural floorplan pairs each side's DSPs with its EBR column.

## 4. The CTRNN and a first-order budget

### 4.1 Definition to implement (the user's `ctrnn.py`)
```
net   = I + Wᵀ·o  (+ sensor_weightsᵀ·sensors)     o = outputs of the previous step
y    += dt · (1/τ) · (net − y)
o     = σ(y + θ)
motor = 2·σ(motor_weightsᵀ·o) − 1                  only when motors exist
```
Defaults in that code: weights and biases ±16 (±25 in `RL_CTRNN`), τ ∈ [1, 2], dt mostly 0.01 (0.0005–0.1 occur),
sizes mostly 2–10 neurons. The update is synchronous: every neuron uses the previous step's outputs, so the hardware
needs old and new output buffers.

### 4.2 Work per Euler step
N² + N·(S + M) multiply-accumulates, N multiplies for the Euler update, N sigmoid evaluations (S sensors, M motors).

### 4.3 Memory and speed (estimates; dense N × N, 16-bit weights, one DSP block)
Words needed: N² weights, about 6N for biases, rates, 32-bit states and double-buffered outputs, plus a sigmoid
table. One EBR holds 256 sixteen-bit words. Cycles per step ≈ N² + 4N.

| N | Weight words | EBRs (≈ of 30) | Cycles per step | Steps/s at 48 MHz | Steps/s at 1 MHz (stream2) |
|---|---|---|---|---|---|
| 8 | 64 | 3 | 96 | 500,000 | 10,400 |
| 16 | 256 | 3 | 320 | 150,000 | 3,100 |
| 32 | 1,024 | 6 | 1,152 | 41,700 | 870 |
| 64 | 4,096 | 19 | 4,352 | 11,000 | 230 |
| 80 | 6,400 | 28 | 6,720 | 7,100 | 150 |
| 128 (weights in one SPRAM) | 16,384 | few + 1 SPRAM | 16,900 | 2,800 | 59 |
| 256 (weights in four SPRAMs) | 65,536 | few + 4 SPRAM | 66,600 | 720 | 15 |

- The dense limit is about N = 80 with EBR only and about N = 250 with SPRAM. SPRAM cannot be pre-loaded from the
  bitstream, so it only works with path B.
- The 48 MHz column assumes the DSP path meets 48 MHz with its pipeline registers on (datasheet: 50 MHz without
  them, worst case). To be tested.
- One DSP block is enough for speed at every size that fits. The other seven are better spent on **several
  independent networks per configuration** (eight N = 16 networks need 8 DSPs and roughly 12–24 EBRs, depending on
  how far state and sigmoid memories can be shared): eight candidates evaluated per load.
- Within one 16,384-cycle stream at the stepped clock: about 1,300 steps for N = 2 and 170 steps for N = 8.

### 4.4 Number formats (hypotheses for the format study, T0.1)
| Quantity | Starting proposal | Why it needs study |
|---|---|---|
| weight | signed 16 bits, Q5.11 (±16, step 0.0005) | fits the MAC16 A input; ±25 needs Q6.10 |
| output o | unsigned, 10–12 fraction bits | the 32-bit accumulator must not wrap: with Q5.11 weights, 12 bits leave room for \|Σ\| < 256 (N ≤ 16 at full-scale weights), 10 bits for N ≤ 64, 8 bits for N ≤ 256. Alternative: a wider sum (two cascaded MAC16 or a fabric adder) |
| state y | 32 bits, about Q12.20 | increments are small (dt/τ ≈ 0.005–0.01); a coarse state stalls before reaching its target |
| rate k = dt/τ | 16 bits unsigned, scale chosen by the compiler from dt and the τ range | plain Q0.16 leaves only about 9 bits for τ ∈ [1, 2] at dt = 0.01 |
| k·(net − y) | (net − y) is wider than 16 bits: two 16×16 multiplies, or truncate with saturation | truncation creates a dead zone near equilibrium |
| sigmoid | EBR table with linear interpolation (256 entries + one multiply: error ≈ 1e-4) | table only: 256 entries ≈ 8e-3, 1,024 ≈ 2e-3, 4,096 ≈ 5e-4. EBRs are scarce and a multiply is cheap |

### 4.5 Architecture options
1. **One time-multiplexed MAC16, parameters and state in EBR, a small controller.** Smallest, easiest to verify,
   fast enough. Recommended baseline.
2. Up to eight MAC16 in parallel: either eight independent networks or one large network eight times faster.
3. Per-neuron parallel hardware in the fabric: not sensible on this chip (multipliers in LUTs are too large).

LUT truth tables (CRAM) can also hold constants and can be patched like BRAM bytes, but 16 bits per logic cell makes
them useful only for small structural constants (sizes, masks), not for weights.

## 5. Compiler outline (proposal for discussion)
Input: N, S, M, connectivity, number formats, parallelism. Output:
1. a bit-accurate software model of exactly that hardware (the definition of correct);
2. a memory map: for every weight, bias and rate, its EBR, address, and byte and bit position in the `.bin`;
3. the datapath for that structure (generated once per structure, built with synthesis and place-and-route);
4. a parameter writer: path A (patch the `.bin`) and later path B (loader frames);
5. a resource and timing report, and a refusal with reasons when the network does not fit.

The bgm idea "a genome change is a small, predictable bit change" is kept by the memory map: parameters are plain
bytes at known positions. Structure changes are rare and may take a rebuild.

## 6. Decisions needed from the user (recommended default in brackets)

**Answers (user, 2026-12-10):**

| Decision | Answer | Effect |
|---|---|---|
| D1 definition | "Use the code linked here: https://rdbeer.pages.iu.edu/" | Beer's `CTRNN.cpp` (Evolutionary Agents v1.2) is the definition, not `ctrnn.py`; note 03 |
| D2 sizes | start small and see how efficiently it packs | no size target yet; first circuits have 2 and 5 neurons |
| D3 tasks | oscillator dynamics only, to start | no sensors or motors at first; Beer's two-neuron oscillator and walking CPG are the benchmarks |
| D4 who changes parameters | the memory controller on the RP2350 is the ideal | path B (§1.1) is the target design; path A is used on the way because it needs no new firmware |
| D8a tools | yes to rebuilding nextpnr, yes to a simulator, record it in the docs | nextpnr rebuilt; simulator not installed (no `sudo`, not needed yet); note 02 |
| D10 Bok | either is fine: explore it, use it if it helps | explored; the released version cannot build this datapath yet; note 04 §7 |
| D9 location | (2026-12-09) everything in `ctrnn/` | done |

Not answered, defaults in use until told otherwise: D5 (fixed input streams; oscillators need none), D6 (dense
weight matrix), D7 (synthesis and place-and-route for the datapath, direct byte edits for parameters). D8b (the new
firmware state for path B) and D8c (which boards) still need an explicit go-ahead before any firmware or hardware
step, as the repository's rules require.

The questions as asked on 2026-12-09:
- **D1 Reference semantics.** Is `ctrnn.py` (update order, sensor and motor weights, 2σ − 1 motor output) the
  definition? [Yes. `RL_CTRNN` weight fluctuation later, as path C.]
- **D2 Sizes.** Typical and maximum N, S, M. [Build for N ≤ 16 first (1 DSP, about 3 EBRs); keep the generator
  parametric up to N ≈ 80; SPRAM and larger N later.]
- **D3 What "verified" means.** [Hardware = register-level simulation = fixed-point model, bit for bit; plus
  measured agreement between the fixed-point model and the float code on chosen tasks.] Which tasks (2-neuron
  oscillator, frequency matching, pole-cart) and which ranges of weights, τ and dt must be supported?
- **D4 How fast is "rapid", and who changes parameters:** a search or learning loop on the PC, the RP2350, or the
  FPGA itself? [Path A first because it needs no firmware; path B is the target.]
- **D5 Where the task lives** (sensor values in, motor values out, every step): PC over USB, RP2350 firmware, or
  fixed input streams with recorded outputs? [Fixed streams first.]
- **D6 Connectivity:** a dense N × N matrix where absent links are zero weights (no rebuild), or only existing
  links stored (smaller and faster, rebuild or index table when it changes)? [Dense first.]
- **D7 Tool route:** conventional synthesis and place-and-route for the fixed datapath, with direct bit edits only
  for parameters? [Yes. A hand-placed direct-to-`.asc` datapath stays a later option.]
- **D8 Approvals:** (a) repair nextpnr by rebuilding the existing `~/Desktop/VIVUM/nextpnr` source against the
  host's boost (no download), and/or install a Verilog simulator (links shown first); (b) later, a new firmware
  state for path B under the usual safety procedure; (c) which boards the CTRNN tests may use.
- **D9 Where the code lives. Decided by the user, 2026-12-09:** all CTRNN notes and code are isolated in the
  `ctrnn/` folder of this repository. Assumption to confirm: code there may import the `bgm` package (chip tables,
  packer, interlock, iCEFARM backend) and read `refs/`, but edits nothing outside `ctrnn/`.
- **D10 Role of Broccoli's Bok** (§8): description language for the datapath, a collaboration target, or a source
  of ideas? [Adopt its test discipline now; try the language in a small side experiment; decide after.]

## 7. Questions answered by tests

### 7.1 Phase 0: offline, no hardware, no downloads
| # | Test | Question it answers |
|---|---|---|
| T0.1 | Fixed-point CTRNN model with configurable formats, compared with the user's float code on the D3 tasks | Which word lengths, sigmoid method, rounding and saturation are enough? What are the acceptance numbers? |
| T0.2 | Three throw-away designs through yosys → arachne-pnr → icepack → icetime: an EBR ROM with a counter, an `SB_MAC16` multiplier, an SPRAM write/read | Does the installed tool chain build hard-block designs for the UP5K? Is the file 104,090 bytes? Is DSP timing reported? If not: repair nextpnr (D8) |
| T0.3 | Run those files through S3 and S4 | Do tool-built designs pass the interlock? Which tiles own the first 288 CRAM bits of bank 0, which must stay empty? |
| T0.4 | Simulate the same designs with yosys `sim` or CXXRTL and the `cells_sim.v` models | Is a usable register-level simulation possible with what is installed? |
| T0.5 | Map `.ram_data` ↔ INIT parameters ↔ address and bit order (256×16 mode) ↔ byte and bit in the `.bin`; CRC rule | The specification of the path A patcher |
| T0.6 | Decode the DSP tiles of T0.2 with `icebox_explain`; repeat for all eight sites | Which bits configure a MAC16, including the (0,15) special case? |
| T0.7 | (if D10 allows) Bok side experiment: add → multiply → accumulate loop, inspect the Verilog, synthesize for UP5K | Is the generated logic small and correct enough (signed multiply, DSP inference, memories)? |

### 7.2 Phase 1: hardware, one board, stream2 as it is, health check after each step (needs the go-ahead)
Every component gets the same serial shell and the same pass rule: **every sampled bit equals the model**, for
corner cases and random vectors, repeated, then on a second board.

| # | Component | What is checked |
|---|---|---|
| H1 | Serial shell: shift in, shift out, frame decoder | echo patterns; LUT-only, so the existing read-back simulation also applies |
| H2 | EBR as ROM | a pre-loaded pattern reads back as written in the `.asc`; behaviour of the first read after configuration |
| H3 | Bitstream patcher (path A) | patched images read back correctly; only BRAM bytes and the CRC differ from the template |
| H4 | EBR write and read through the shell | random writes, write mask, read during write at the same address (record what happens) |
| H5 | MAC16 multiply | signed × signed, signed × unsigned, extremes, random; with and without registers; all eight sites |
| H6 | MAC16 accumulate | load, add, subtract, hold, wrap at 32 bits, pipeline latency |
| H7 | Sigmoid unit | full input sweep equals the model; error against float as predicted by T0.1 |
| H8 | Euler update unit | y ← y + k·(net − y): corner cases, saturation |
| H9 | One neuron with a self-connection, then the N = 2 oscillator | whole trajectories equal the fixed-point model; then period and amplitude against the float model |
| H10 | EBR retention across a reload (TN-02002 §3.6.3) | load pattern P, then an image without the BRAM section: is P still there? Needs an offline check first that such an image can pass the fixed-size protocol |
| H11 | DSP at 48 MHz | free-running self-checking version of H5/H6 on several boards, including the slow board C |

### 7.3 Phase 2: after D4 and D8
Path B firmware (several streams per configuration), per-step input and output, larger N, eight DSPs, SPRAM,
timing at 48 MHz.

## 8. Broccoli Micro repositories (read 2026-12-09)
- **What is there.** 63 public repositories. The core is `bok` (v0.16.1, active this week), a circuit compiler with
  two back ends: (1) data-level `func` processes with channels (`send`, `recv`, `probe`) and fixed-point types
  (`fixed<width, offset>`, `ufixed`) compiled to clocked Verilog modules with valid/ready ports; (2) wire-level
  `proto` descriptions compiled to quasi-delay-insensitive production rules, SPICE and layout (sky130). The second
  is a chip-design flow, not an FPGA flow. Supporting libraries: `flow`, `arithmetic`, `verilog`, `chp`, `hse`,
  `prs`, `petri` and their parsers and interpreters.
- **`PUFFS`** (a fork): pytest + cocotb, Python gold models, channel-level sources and sinks with random rates,
  fixed-point helpers. Needs Python ≥ 3.14, cocotb ≥ 2.1 and a simulator (default Icarus).
- **Commits read** (shallow clones, 2026-12-09): `bok` 9847760, `flow` f5354d8, `interpret_flow` eda478e, `verilog`
  3e0f9a7, `interpret_verilog` 1981b12, `arithmetic` be6e75b, `PUFFS` 6476620, `choy` 83f3047, `ckt` d15f640.
- **Not found:** memory inference, examples that instantiate FPGA hard blocks, any FPGA board flow. Verilog export
  writes a plain `*` for multiplication, so signedness of generated multiplies must be checked.
- **Use for this project.**
  1. Copy the discipline now: every component has a gold model and a randomized channel-level test including
     back-pressure. This is the "tiny verified component" rule, with or without Bok.
  2. Consider valid/ready channels between components (memory reader, MAC, sigmoid, Euler update, loader): a
     component's internal timing can change without breaking its neighbours. The cost is some handshake logic; a
     central controller is smaller. Decide after the first two components.
  3. Possible front end later (T0.7): control and dataflow in Bok, hard blocks wrapped in hand-written Verilog.
  4. Caution: the README installs with `curl … | sudo bash` into `/usr/local`. Prefer a source build or an
     unprivileged install after the download is approved.
  5. The clockless side matters only if we later want clockless CTRNN circuits in the fabric (production rules
     mapped to LUTs with feedback through bgm's loop-capable compiler): a research branch, not a first step.

## 9. Order of work and status
1. ~~The user answers the decisions.~~ Done 2026-12-10 (§6).
2. ~~T0.1 (model and number formats) and T0.2–T0.7 (tool and bitstream probes), offline.~~ Done 2026-12-10:
   notes 02 (tools, references), 03 (reference model, formats), 04 (probes).
3. **Next, offline:** the components as register-level designs, each equal to the fixed-point model bit for bit in
   simulation: serial shell, block RAM read and write, multiply-accumulate step, sigmoid unit, Euler update unit,
   one neuron, the two-neuron oscillator.
4. Then, with the user's go-ahead and a named board: the same components on hardware with stream2 (H1–H9), and
   the first complete oscillator with parameters set through the bitstream (path A).
5. In parallel, on paper first: the RP2350 memory controller (path B): protocol, pins, safety checks, what changes
   in the firmware. Proposed to the user before anything is built.
