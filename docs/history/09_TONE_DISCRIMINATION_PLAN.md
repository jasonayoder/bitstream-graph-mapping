# Tone discrimination (Thompson-style) — plan and reference

Status: **stages 0-6 complete**; dithered readout (`tonesrc=gpout`, docs/12) deployed in the `tone` state and the client default (2026-11-28; detector 0.9996 dithered). Next: stage 7 (evolution; the user has a configuration in mind). Decisions: `07_DECISIONS_AND_OPEN_QUESTIONS.md`.
Update the "Status" column of the test plan (section 8) as stages are completed.

## 1. Goal
Reproduce Thompson's tone-discrimination task on the pico2-ice: the FPGA receives one square-wave
input whose frequency switches between two tones, and its output must be high for one tone and low
for the other. Three adjustable parameters serve the research questions:
- **tone frequencies** (some pairs may be harder to discriminate);
- **measurement duration** (what is the minimum evaluation time that still evolves the behaviour?);
- **clock on/off, plus a divider** (a clocked version is a solvable stepping stone; clockless is the
  real Thompson setting).

Reference (from memory; to verify against the paper, see 9.1): Thompson (1996) evolved a circuit on a
10×10 corner of a Xilinx XC6216 with no clock to discriminate 1 kHz from 10 kHz; each evaluation was
10 tones × 500 ms (5 of each, random order); the output was integrated (analog) per tone; fitness was
the normalised separation of the integrated output between the two tone groups.

## 2. Decisions (2026-11-27)
| # | Topic | Decision |
|---|---|---|
| 1 | Tone pin | **FPGA 26 / GPIO 24** (IO cell (18,31,0), same IO tile as the output pin 27 at (18,31,1)). Keep the pin a parameter internally so "configurable pin" (option D) can be added later |
| 2 | Sequence | **Client generates the explicit list of (tone, duration) segments; firmware only plays it** (E). Default policy **B**: balanced random order (equal total time per tone), minimum switch count K, random segment lengths. Policy **C**: Thompson's fixed 5 + 5 × 500 ms, random order, for reproduction |
| 2b | Randomness | Both: seed **per generation (default)**, or new sequence per evaluation. Seed and full sequence logged with every result |
| 3 | Fitness | **Thompson's own fitness** (eqn. 1, polarity-free, k1/k2 calibrated so passthrough = 0; `fitness_thompson` + `calibrate`) with policy C — decided after reading the paper (2026-11-27). C and D remain available for later experiments. A toggle-on-change circuit is accepted, as in the paper |
| 4 | Clockless | **B**: firmware supports clock off from day one; loop-capable genome + compiler designed in parallel with clocked experiments |
| 4b | Clock | On/off **plus divider** (48 MHz ÷ n). Random clock phase per switch: not now (possible later option) |
| 5 | Timing | **D**: start at 1 kHz vs 10 kHz, 10 × 500 ms (5 s), then sweep down 5 s → 0.5 s → 0.05 s |

Output stays on **FPGA 27 / GPIO 20** (proven path).

## 3. Safety (applies to every stage; not optional)
This is the first time the RP2350 **drives** an FPGA pin. If the FPGA also drives that pin, two outputs
fight (possible pin damage over time). Known facts that make this real:
- The discovery design and **all batch-3 designs drive FPGA pin 26 as an output** (checked 2026-11-27
  by decoding the .bin files). Single-output designs (e.g. `ring16`) drive only pin 27.
- The iCE40 keeps its configuration when the RP2350 reboots, so a board can still be running an
  earlier design (driving pin 26) when the tone firmware starts.

Rules:
1. **S1 — never drive before own verified load.** The tone firmware keeps GPIO 24 as an input (high-Z)
   at boot and while loading. It drives GPIO 24 only after (a) the received bitstream passed the
   interlock (S3) and (b) the firmware itself read CDONE (GPIO 40) high — note that pico-ice-sdk's
   `ice_cram_close()` does **not** report CDONE (it returns the CRESET pin state). It returns GPIO 24 to input
   before reporting results and on every error path. Optionally hold CRESET low (all FPGA IOs high-Z)
   until the new bitstream loads.
2. **S2 — weakest drive:** GPIO 24 pad at 2 mA drive strength, slow slew.
3. **S3 — firmware interlock:** before loading, the firmware checks the output-enable bits of every
   FPGA pin the RP2350 drives — pin 26 (tone) **and pin 35 (clock)** — at their fixed positions in the
   104,090-byte bitstream (plus size and header) and **refuses** any bitstream that enables an
   output on those pins (it then never drives GPIO 24 for that evaluation and reports `rejected`). Bit
   offsets are derived offline by diffing packed bitstreams (stage 0c) and tested with known-bad files.
4. **S4 — client verifier:** the client decodes every bitstream before sending (icebox) and rejects any
   that drive pin 26, or any pin other than 27 (stage 0c). Two independent checks (S3, S4).
5. **S5 — compiler owns IO:** evolution mutates the graph only; IO cells come from a fixed template
   (input on 26, output on 27, clock on 35).
6. **S6 — usual rules:** one board (C47D0549D1C3DCA2), via iCEFARM only; watchdog → bootloader safety
   net in the firmware; loader-safe PIO layout (pio1 at GPIO base 0 with a free SM for pico-ice-sdk's
   FPGA loader); health check after every hardware step; a go-ahead before every hardware step and
   before any iCEFARM change (`-p icefarm`, dry-run first).
7. **S7 — clockless loops (later):** combinational loops can oscillate at hundreds of MHz; cap the
   number/size of loops in the genome and watch board temperature (RP2350 sensor) in long runs.
8. **S8 — failure-mode tests use a disarmed build:** any test that deliberately sends a bad bitstream
   (to check the interlock) runs on a firmware build with the tone output compiled out, so an
   interlock bug cannot cause a conflict.

## 4. Architecture
```
client (Python)                         RP2350 tone firmware                       FPGA
  sequence policy B / C  --header-->     parse params, check interlock (S3)
  seed per generation                    load bitstream, wait CDONE
  verifier (S4)          --bitstream->   clock: GPOUT 48 MHz / n on GPIO 21, or off  -> pin 35
                                         tone: PWM on GPIO 24 (2 mA), switches  -----> pin 26
                                               at period boundaries
                                         measure GPIO 20 per segment: high time,  <--- pin 27
                                               rising edges
  fitness A / C / D      <--result----   report per-segment raw data, GPIO 24 -> input
```
Firmware basis: v2 s3e (watchdog safety net, exact hardware timer, loader-safe PIO, header parsing).

## 5. Protocol (draft)
Header line before the bitstream (client builds it from the sequence policy):
```
T clk=1 div=1 fa=1000 fb=10000 settle_us=0 report=high seq=A500000,B500000,A500000,...\n
```
- `clk` 0/1; `div` integer ≥ 1 (48 MHz ÷ div); `fa`, `fb` in Hz; `settle_us` excluded from scoring
  after each switch; `seq` = tone letter + duration in µs per segment (≤ 256 segments); `report`
  chooses which number goes after `pulses:` (see below).
- Validation in firmware: frequencies in range, every segment ≥ 10 periods of its tone, total ≤ 30 s,
  line length limit; reject otherwise (no drive).
Result line:
```
pulses: N tone: ok n=10 fa=1000.0 fb=10000.0 seg: A,500012,250006,500;B,499987,0,0;...\r\n
```
- per segment: tone, actual duration µs (switches happen at period boundaries, so durations are
  quantised; actual values reported), output high time µs (or high samples), output rising edges.
- `pulses: N` stays first so stages 1-4 can run through the **existing** pulsecount parser via route A
  (N = the metric chosen by `report=`, e.g. tone edges, high time, edges on GPIO 20).
- Errors: `pulses: 0 tone: rejected <reason>` (interlock) / `tone: error <reason>`.

## 6. Firmware design notes (to confirm in stage 0)
- **Tone:** PWM slice on GPIO 24 (slice 4, channel A — to confirm for RP2350B). TOP/CC are double-
  buffered and latch at wrap, so a frequency change takes effect at a period boundary (no runt
  pulses); the wrap IRQ timestamps each actual switch. Actual achieved frequency reported.
- **Clock:** `clock_gpio_init(21, clk_usb, div)` for on; GPIO 21 to SIO output low for off.
- **Measurement on GPIO 20:** pio0 SM0 = existing edge counter; pio0 SM1 = high-time counter (counts
  sample ticks while the pin is high). Read at each segment boundary without stopping (`mov isr, x;
  push` — verify this is safe on a running SM in stage 4). pio1 untouched (loader).
- **Segment timing:** hardware alarm / PWM wrap IRQ; per-segment totals, not waveforms (5 s at 1 MHz
  would not fit in RAM).
- **Settle window:** applied by reading the counters at switch + settle_us.

## 7. Compiler / genome work
1. **Pin → graph input routing** (reverse of the span router), IO cell (18,31,0) configured as input.
2. **Template** with input 26, output 27, clock 35, all else unused; verifier (S4) built in.
3. **Graph model with an external input node** ("tone"): cycle model driven by a known input waveform,
   so clocked designs can still be predicted exactly.
4. **Region option** (e.g. a small tile region near the top edge, like Thompson's 10×10 corner).
5. **Clockless genome (parallel track):** allow combinational loops; no cycle-model prediction
   (measured only); loop caps (S7); compiler checks still apply (decompile, contention, stray spans).

## 8. Cautious test plan (smallest steps; stop at the first surprise)
Every hardware step: one board, go-ahead first, health check after (`firmware/health_check.sh`).
Firmware builds: reproducibility check (`firmware/repro_variant.sh`) and safety-net disassembly
check before first use. Stages 1-4 use route A (file swap; only `pulses:` visible) so no iCEFARM
change is needed until stage 5.

| Stage | Smallest check | Expected | Proves | Status |
|---|---|---|---|---|
| **0 Offline** | | | | |
| 0a | Schematic: series resistors / other connections on the GPIO 24 ↔ FPGA 26 net | documented | how hard a conflict would be; nothing else on the net | **done 2026-11-27** (section 10) |
| 0b | Thompson paper: confirm task details (show link before downloading) | documented | defaults match the original | **done** (section 10) |
| 0c | Interlock + verifier: derive pin-26 output-enable bit offsets by diffing packed bitstreams; firmware-style check in Python; must **accept** ring16 and **reject** discovery.bin and all batch-3 bins | 1 accept, 6 reject | S3/S4 logic is right before it ever runs on a board | **done**: 17/17 cases; extended to pin 35 (section 10) |
| 0d | Compiler: input routing + passthrough design (26 → 27), inverter, registered sampler; offline sim with a tone waveform | sim = prediction | input path works offline | **done**: 5/5 (section 10) |
| 0e | Client: sequence policies B and C, seed handling, fitness A/C/D on synthetic data (constant, passthrough, perfect, toggle-on-change) | perfect → max; constant, passthrough → chance; toggle: see finding | fitness can't be gamed by trivial circuits | **done**: pass; toggle finding (section 10) |
| 0f | Firmware build (all features compiled, tone output **disarmed** and **armed** variants); repro check; disassembly: safety net first, GPIO 24 only set to output after the CDONE check | builds, reproducible | ready for hardware | **done** (section 10) |
| **1 Clock control** (route A, ring16 only; GPIO 24 never driven) | | | | |
| 1a | New firmware, clk=1 div=1 | ring16 = 1,500,000 ±0.001 % | new firmware behaves like s3e | **pass** 1,499,992 |
| 1b | clk=1 div=2 | 750,000 | divider works | **pass** 749,995 |
| 1c | clk=0, then clk=1 in the next evaluation | 0, then 1,500,000 | clock off works and recovers | **pass** 0, 1,499,997 |
| **2 Interlock on hardware** (disarmed build, S8) | | | | |
| 2a | Send ring16 | `accept` | interlock accepts a safe file | **pass** (1,499,992) |
| 2b | Send discovery.bin (drives pin 26) | `rejected`, FPGA not loaded | interlock refuses a dangerous file | **pass** (code 91000000 = pin26_PINTYPE_4, reply 0.4 ms after upload: not loaded) |
| **3 Tone output** (armed build; FPGA loaded with ring16 = pin 26 is an input) | | | | |
| 3a | Tone 1 kHz on GPIO 24; count GPIO 24 itself (pad loopback) | 1,000 /s | tone generator + S1 ordering | **pass** 1,000 (first attempt had been blocked by the permission system; user approved armed runs) |
| 3b | Tone 10 kHz | 10,000 /s | second tone | **pass** 9,999 |
| 3c | Sequence A100ms,B100ms; report total tone edges | 100 + 1,000 | switching at period boundaries, timing | **pass** 1,100 |
| **4 FPGA input path** (armed; designs from 0d) | | | | |
| 4a | Passthrough 26 → 27, tone 1 kHz; count GPIO 20 | 1,000 /s | tone reaches the fabric and back | **pass** 999 |
| 4b | Same with clk=0 | 1,000 /s | combinational path works clockless | **pass** 999 |
| 4c | Registered sampler (clocked) | 1,000 /s | clocked input path | **pass** 999 |
| 4d | High-time readout: constant-1, constant-0, passthrough designs | 100 %, 0 %, 50 % | high-time counter, mid-run reads | **pass** 999,956 / 0 / 499,998 µs |
| **5 iCEFARM `tone` state** (worker restart — go-ahead, `-p icefarm`, dry-run) | | | | |
| 5a | Overlay adds `tone` beside `pulsecount_v2`; all 8 boards return; original + v2 health checks | unchanged | worker change is safe | **pass** (applied 2026-11-27 21:32) |
| 5b | 4a/4d designs through the `tone` state, full per-segment results | matches stage 4 | protocol end to end | **pass** (`tone/stage5b_test.py`) |
| **6 Hand-made controls** (before any evolution) | | | | |
| 6a | Hand-built clocked frequency detector (count clocks between tone edges, threshold) | fitness A ≈ max, C ≈ 100 % | the task is solvable; fitness works on hardware | **pass**: Thompson fitness 0.99962 |
| 6b | Negative controls: constant, passthrough, toggle-on-change | chance level | no trivial cheat scores well | **pass**: const1/const0/passthrough/inverter and detector-with-clock-off all ≤ 0.00002 (toggle-on-change not built: it needs frequency sensing itself) |
| **7 Evolution, clocked** | small population, short runs; then the duration sweep (5 s → 0.5 s → 0.05 s) | | | |
| **8 Clockless** | after the loop-capable compiler exists; S7 caps; repeat 4b/6 first | | | |

## 9. Open items (updated 2026-11-28)
1. ~~Thompson's protocol and constants~~ done (0b, section 10).
2. ~~Series resistors~~ done (0a: none on GPIO 24 ↔ FPGA 26).
3. ~~PWM slice / running-PIO reads~~ done (stages 3-4).
4. Whether to hold CRESET low between evaluations (S1 option) — not needed so far (interlock + CDONE).
5. ~~Result-line length~~ buffer 22 kB (256 segments × 8 fields fits); worker parser fine.
6. Analog wiring on one board (section 11.1) and measuring the real analog drift.
7. Later: configurable tone pin (option D), random clock phase per switch, temperature logging,
   clockless (loop-capable) genome.
8. **Stage 7 evolution: configuration from the user (next chat).**

## 10. Stage 0 results (2026-11-27)
**0a — schematic (Rev2, rendered and read as an image, not via text extraction):**
- GPIO 24 → ICE_26 is a **direct connection, no series resistor**. GPIO 22 → ICE_20_G3 has a 27 Ω series
  resistor (R34); GPIO 21 → ICE_35_G0 (clock) has 27 Ω (R6).
- FPGA 26 = IOT_39a. The net also goes to **header J3 pin 10** (PMOD); J3 appears crossed out (not
  fitted?) in the drawing — to confirm on the physical board. If fitted and used, an external device
  shares the net.
- The drawing confirms the measured GPIO ↔ FPGA map (20↔27, 23↔19, 24↔26, 25↔23, 26↔21, 27↔18 …), so
  the old wrong "schematic text" map was a text-extraction error.
- Consequence: a pin-26 conflict is limited only by the two drivers. Rules S1-S4 are the protection;
  FPGA 20 / GPIO 22 (27 Ω) would be the more forgiving tone pin if wanted later.

**0c — interlock:** `tone/interlock.py` (results in `tone/interlock.json`).
- Output-enable bits derived by flipping each bit, repacking and diffing (each flip changes exactly one
  body bit + the CRC bytes 104085-104086): pin 26 = byte 74410 bits 4 (PINTYPE_4) and 5 (PINTYPE_5);
  pin 35 = byte 29181 bits 7 and 6. Header = first 64 bytes; size 104,090.
- Self-test 17/17: accepts ring16; rejects discovery + all 5 batch-3 bitstreams (pin 26 output),
  ring16 with each of the 4 bits set, wrong sizes, wrong header, all-zeros, all-ones. The full-decode
  client check (S4) independently rejects every unsafe file too.
- All 36 bitstreams ever built in this project have pin 35 output-disabled (scan).

**0e — client:** `tone/sequence.py`, `tone/fitness.py`, `tone/selftest_client.py` — PASS.
- Policy B: exact total, equal time per tone, ≥ K switches, min lengths, seeds reproducible; policy C
  = 5 + 5 × 500 ms; segments with < 10 periods rejected; header ≈ 140 chars (10 segments), ≈ 1.9 kB
  (256 segments).
- Fitness on synthetic circuits: constants and passthrough at chance (A = 0, C = 0.5), perfect = 1/1,
  inverted = A 1 / C 0, lagged slightly below perfect.
- **Finding (corrects the design discussion):** a circuit that toggles its output at every tone change
  tracks the tone under **any** two-tone sequence, including policy B (consecutive runs always
  alternate; repeats only lengthen a run). So polarity-free fitness A gives it 1.0, exactly as
  Thompson's fitness would. Fixed-polarity fitness C gives it 0 or 1 depending on the first tone
  (mean 0.5, bimodal → lucky individuals). Mitigation (tested): score C over **two sequences per
  individual, one starting with each tone** (bitstream reloaded between) → toggle = exactly 0.5.
  Policy B remains useful for equal time per tone and random lengths. **Decision (user): use Thompson's
  version** (polarity-free; toggle-on-change accepted; no mitigation).

**0d — input path:** `tone/designs.py` → `build/tone/*.bin`, `TONE_0D.md` — 5/5 PASS, rebuild byte-identical.
- Pin 26 input settings learned from arachne-pnr: `IOB_0 PINTYPE_0`, `IoCtrl IE_1`, `IoCtrl REN_1` in IO
  tile (18,31).
- Input buffer = a graph node `{"ext": "tone"}` compiled as a normal LC; a new reverse router
  (`route_from_pin`, collateral-free like `route_to_pin`) connects pin 26's D_IN to one of its LUT
  inputs. Pin 26's D_IN reaches tiles (17,30), (18,30), (19,30) directly; in tile (18,30) the route
  is 2 switches.
- Designs: tone_pass, tone_inv, tone_reg (registered sampler), tone_const1, tone_const0. All: 0
  contention, 0 stray spans, S3 + S4 accept (inputs only pins 35 and 26, output only 27), pin-level
  simulation (icebox_vlog netlist + yosys testbench generating the tone) = model **exactly, at lag 0**.
- Negative controls: each netlist against a wrong model is detected (pass vs inverted, const vs pass,
  registered vs passthrough). A lag tolerance was removed because it hid a register.

**0f — firmware:** `firmware/tone_fw/` (build: `firmware/build_tone.sh` → `firmware/out/tone_t0|t1.*`).
- `tone_parse.h` (header parser/validator + interlock) is pure C, compiled into the firmware **and** into
  a host test (`tone_fw/host_test.c`): 4 valid headers (incl. a 256-segment policy-B header) accepted,
  15 invalid ones rejected with the right reason; interlock accepts ring16 + 5 tone designs, rejects
  discovery + 5 batch-3 bitstreams. `interlock.h` is generated from `tone/interlock.json`.
- Firmware = pulse_count_v2's USB/bitstream state machine + watchdog safety net, plus: T header (one-shot),
  interlock before loading, own CDONE read, clock on/off/÷div after loading, PWM tone on GPIO 24 (slice
  4 A, 2 mA, slow slew, common divider so a switch only changes the double-buffered TOP/CC = no runt
  pulses), counters on pio0 only (GPIO 20 edges + high time at 75 MHz sampling, GPIO 24 edges for the
  loopback test), per-segment report, GPIO 24 released before every report. Tones limited to 10 Hz -
  200 kHz (switch logic needs > ~2 us half periods).
- Builds t0 (disarmed) and t1 (armed): no warnings; rebuild byte-identical; both start with the safety
  net; disassembly: t0 has **0** `gpio_set_function(24, PWM)` call sites, t1 exactly 1; source check:
  the only path to it passes interlock → params → release → load → CDONE.
- The blue LED (GPIO 9) shares PWM slice 4 (channel B) but is driven as plain SIO by ice_led: no conflict.
- `pulse_run.py` now accepts `T` header lines (route A stages 1-4).
- Note for later stages: iCEFARM's client waits 30 s for a result by default, so evaluations near the
  30 s firmware limit need a longer client timeout.

**0b — Thompson (1996), read 2026-11-27** (`docs/references/thompson1996/thompson1996_evolved_circuit.pdf`):
- Task: 1 kHz vs 10 kHz square waves, no clock, 10 × 10 corner of an XC6216; output ideally +5 V for one
  tone and 0 V for the other.
- Evaluation: FPGA reset asserted, configured, then **five 500 ms bursts of each tone, shuffled into a new
  random order every time, no gaps**. An analogue integrator, reset at the start of each tone,
  integrates the output voltage over that tone.
- Fitness (eqn. 1): (1/10)·|k1·Σ_{1 kHz} i_t − k2·Σ_{10 kHz} i_t|, k1 = 1/30730.746, k2 = 1/30527.973,
  calibrated so a circuit copying input to output scores 0; with k1 = k2 = 1 such useless circuits
  were an inescapable local optimum.
- **Warning in the paper:** earlier attempts whose evaluation only looked at whether the output was above
  or below the logic threshold **failed**; a finely graded measure was essential. Our measurement is the
  time-average of the *digital* output (high time / duration) — graded in time, but blind to analogue
  levels between the thresholds. Risk to watch; FPGA pin 27's RP2350 pin (GPIO 20) has no ADC.
- GA: population 50, 1 elite, linear rank selection (best = 2× median), single-point crossover 0.7,
  ~2.7 mutations per genotype (SAGA), 1800-bit genotype; perfect by ~generation 4100 (of 5000).
- Decisions: fitness = his eqn. 1 (polarity-free); sequence = his policy C. Toggle-on-change accepted.

**J3 (open question 0a):** J3 (and J2) are the 2×20 0.1" header positions along the board edges; the
KiCad schematic has `dnp yes` and the manufacturing BOM lists "J2,J3 Conn_02x20 DNP" — **not fitted at
the factory**. Boards are unmodified (user), so J3 pin 10 is a bare pad: nothing else is on the
GPIO 24 / FPGA 26 net.

**Stage 1 (hardware, 2026-11-27, board C47D0549D1C3DCA2, route A, disarmed builds, ring16):**
- First attempt with `tone_t0`: **0 pulses** (24 ms after upload, i.e. an early exit). Stopped; board
  healthy. Diagnostic build `tone_t0d` (same, but error paths report codes) returned 93011111: all five
  load steps succeeded but the CDONE read was 0.
- **Cause:** pico-ice-sdk initialises the CDONE pin (GPIO 40) only in `ice_fpga_configured()`, which the
  load path never calls (an uninitialised RP2350 pad reads 0); and ICE_DONE has a 2.2 kΩ pull-up plus
  the "FPGA done" LED D3 straight to ground, so a configured CDONE sits at the LED's forward voltage
  (~1.8-2.1 V), near the digital threshold. **Fix:** read CDONE with the ADC (GPIO 40 = ADC0), configured
  = > 1000 mV. Rebuilt, reproducible, safety checks repeated (0 PWM-on-24 sites in t0/t0d, 1 in t1).
- Results with `tone_t0d`: 1-0 no header 1,500,002; 1a 1,499,992; 1b (÷2) 749,995; 1c clock off 0 then
  on again 1,499,997 — all pass, health checks 6/6 (incl. the two failed attempts).

**Stage 2 (hardware, 2026-11-27, `tone_t0d`):** 2a ring16 accepted (1,499,992); 2b discovery.bin (drives
pin 26) refused with code 91000000 (pin26_PINTYPE_4) 0.4 ms after upload, i.e. before any load. Health
checks 2/2. A pin-35 negative test was deliberately NOT run on hardware: the RP2350 always drives pin 35
(clock), so a broken interlock would make that test itself a conflict; the host tests cover pin 35.

## 11. Analog readout (question raised 2026-11-27)
> Consolidated, current version (channels, parts, procedure, diagrams): [reference/analog-wiring.md](../reference/analog-wiring.md) (2026-12-11).

- The current plan measures the **digital** output (GPIO 20 read as 0/1, high time accumulated at 75 MHz
  sampling + edge count): graded in time, but blind to voltages between the logic thresholds, to runt
  pulses that never cross the RP2350 input threshold, and to glitches shorter than ~13 ns.
  Thompson integrated the analogue output **voltage**; his earlier threshold-only attempts failed.
- **No FPGA user pin reaches an ADC on an unmodified board** (schematic, rendered): RP2350B ADC inputs
  are GPIO 40-47; GPIO 40 = ADC0 = FPGA CDONE (dedicated configuration pin, not drivable by a circuit);
  GPIO 41-47 = ADC1-7 go only to pads of the unfitted J2/J3 headers (ADC2 also to button PB). Fitted
  connectors: USB-C (J1), JST-SH 3-pin (J5), 22-pin FPC camera connector (J6, GPIO 16-19).
- **Minimal modification:** on header J3, pin 9 = ICE_27 (our output pin) and pin 19 = ADC1 (GPIO 41).
  A short wire J3-9 → J3-19 on ONE board gives an analogue copy of the output in parallel with the
  digital path (ADC input is high impedance; GPIO 20 keeps working). Optional RC (series R J3-9 → J3-19,
  C from J3-19 to a GND pad) = a physical integrator / anti-alias filter, closer to Thompson.
  RP2350 ADC: 12 bit, 500 kS/s, 0-3.3 V. Firmware would average ADC samples per segment (DMA).
- **Decision (2026-11-27): option B ii** — continue with the digital readout now; add the analog path
  with an RC integrator on ONE board (C47D0549D1C3DCA2) at the next on-site visit, then compare both
  readouts on the same circuits.

### 11.1 Wiring procedure (board C47D0549D1C3DCA2 only)
Annotated pinout (wires ①–③ and keep-clear pins): [figures/pico2ice_J3_wiring.png](../figures/pico2ice_J3_wiring.png)
(SVG: `docs/figures/pico2ice_J3_wiring.svg`, based on the user's pinout drawing).

Location (manufacturing position file + assembly drawing): with the component side up and USB-C at
the bottom, **J3 is the row of 2×20 holes along the right-hand long edge**; **pin 1 is at the end away
from USB-C** (chamfered corner of the outline; usually a square pad). Odd pins form one column (the one
with pin 1), even pins the other. **Pin 9 (ICE_27, output) = 5th hole, pin 13 (GND) = 7th hole, pin 19
(ADC1) = 10th hole of the pin-1 column.** GND also at 14, 31, 32. Neighbours to keep clear: pin 10 =
ICE_26 (**tone input**, directly beside pin 9), 7 = ICE_19, 11 = ICE_21, 17 = ICE_DONE|ADC0, 21 = ADC2|PB.
**Circuit (revised 2026-11-27, see 11.4):**
- **Raw path:** J3-9 → J3-19 (ADC1, GPIO 41) with a **plain wire** (also makes iCEFARM's VarMax read pin 27).
- **Integrator path:** J3-9 → **10 kΩ** → J3-37 (ADC3, GPIO 43); **100 nF** ceramic from J3-37 to J3-31 (GND).
  τ = R·C = 1 ms. J3-37 = 19th hole of the pin-1 column; J3-31 = 16th; neighbours of 37: 35 = Vbus,
  39 = ADC5|VREF, 36 = Vin, 38 = ADC4 — keep clear (Vbus/Vin carry USB power).
Steps:
1. Unplug the board's USB cable (iCEFARM marks it missing; when re-plugged it re-flashes the default
   firmware and returns to "available" by itself). ESD care.
2. Preferred: solder a 2×20 (or 1×20 for the pin-1 column) 0.1" header into J3, then build the RC on a
   tiny breadboard/perfboard with female jumper leads to J3-9, J3-19, J3-13 (changeable later without
   soldering). Alternative: solder the resistor and capacitor leads directly into the three holes.
3. Before power: with a multimeter in continuity mode, check **no** connection between J3-9 and J3-10,
   J3-8, J3-7, J3-11; between J3-19 and J3-17, J3-18, J3-20, J3-21; between J3-37 and J3-35, J3-36,
   J3-38, J3-39; J3-31 ↔ USB-C shell = connected (confirms GND and the numbering). Expect ~0 Ω J3-9 ↔
   J3-19 and ~10 kΩ J3-9 ↔ J3-37.
4. Re-plug; it should return to "available" in iCEFARM. Then the analog tests (stage A below).
Safety: GPIO 41 and 43 are only ever analog inputs (tone firmware) or untouched (other firmwares); the
10 kΩ limits current on the integrator path to < 0.33 mA. The raw wire puts GPIO 41 directly on pin 27,
which is fine because nothing ever drives GPIO 41.

### 11.1b Parts to order for the site visit (2026-11-30)
The circuit of 11.1 needs only passives; the firmware already integrates digitally (it sums ADC samples
per segment = an integrator reset at every tone, like Thompson's), so the RC is a physical low-pass /
anti-alias stage, not a resettable op-amp integrator. Quantities include spares.

| # | Part | Spec | Qty | Example (verify suffix/stock before ordering) |
|---|---|---|---|---|
| 1 | Header for J3 | 2×20, 0.1" (2.54 mm), straight, through-hole, male | 2 | Sullins PREC020DAAN-RC (DigiKey S2012EC-20-ND) |
| 2 | Resistor, integrator | 10 kΩ, 1 %, metal film, 1/4 W, axial | 10 | any 1 % metal film (e.g. Vishay/Dale CMF55 or Yageo MFR-25) |
| 3 | Capacitor, integrator | 100 nF, **film** (PET/PP), 50–63 V, 5 mm pitch | 5 | WIMA MKS2 100 nF 63 V (MKS2C031001A00 + suffix, e.g. …KSSD), or KEMET R82 / Panasonic ECQ-E |
| 4 | Spare τ values | resistors 4.7 k, 22 k, 47 k, 100 k (1 %); film caps 47 nF, 220 nF, 1 µF | 5 each | same series (τ from 0.5 ms to 100 ms) |
| 5 | Jumper leads | female–female 0.1" Dupont, 10–15 cm | 1 pack (≥10) | any |
| 6 | Mini breadboard or perfboard | 170-point mini breadboard, or 0.1" perfboard scrap | 1 | any |
| 7 | (optional) Wire | 26–30 AWG solid hook-up wire, for the raw J3-9 → J3-19 link | 1 m | any |

Why film for the capacitor: an X7R ceramic 100 nF loses a noticeable fraction of its capacitance with DC
bias and temperature and can be microphonic; a film (or C0G) capacitor keeps τ stable, which matters
when comparing tiny tone differences. A C0G 100 nF ceramic is an acceptable substitute.

Bring (tools): soldering iron + fine tip, solder, flux, desoldering wick, flush cutters, multimeter
(continuity + resistance, step 3 of 11.1), ESD strap, Kapton tape (to mask neighbouring J3 holes 10,
35, 36, 38, 39), small label for the board ("ADC mod: J3-9→19 raw, J3-9→10k→37 RC").

**Solderless options (2026-11-30).** From the KiCad file (Board/Rev2/pico2-ice.kicad_pcb): J3 holes are
plated, drill 1.0 mm, pad 1.7 mm; the pin-1 (odd) column, which holds every pin we need (9, 13, 19, 31, 37),
is 3.81 mm from the right board edge (even column 1.27 mm). Holes counted along that column from the end
away from USB-C: pin 9 = 5, pin 13 (GND) = 7, pin 19 = 10, pin 31 (GND) = 16, pin 35 (VBUS!) = 18, pin 37 = 19.
1. **Pogo-pin edge clip (recommended):** 2.54 mm single-row spring clamp, jaw depth ≥ 5 mm, pointed/crown
   tips, removable pins; RC on a mini breadboard, Dupont leads to the clip. Two short clips (holes 5–10 and
   16–19) are easier than one long one. Leave the position over pin 35 (VBUS) empty/unconnected and make
   sure the clip's pins are not bused.
2. **Bent component leads (fallback):** push the R/C leads (0.5–0.6 mm) through the 1.0 mm holes, bend
   them against the barrel, tape with Kapton. No extra parts, removable, but contact quality is uncertain
   (fine for stage A1/A2 sanity checks).
3. Press-fit "hammer header" (e.g. Pimoroni GPIO Hammer Header, 2×20 for 1.0 mm holes): solderless but
   semi-permanent; hammering a board in the hub is risky.
Always do the continuity checks of 11.1 step 3 before re-plugging.

Optional later (not needed for the 11.1 plan): a true resettable integrator (rail-to-rail op-amp, e.g.
MCP6002, + analog switch, e.g. TS5A3166, driven by a spare RP2350 GPIO) — only if the digital
summation turns out to be limited by ADC noise; it would need firmware changes (user go-ahead).

### 11.5 Multi-circuit analog readout: maximum and wiring (2026-11-30, from Board/Rev2/pico2-ice.kicad_pcb)
RP2350B ADC0–7 = GPIO 40–47; ADC0 = FPGA CDONE (unusable) → **at most 7 analog readouts = 7 circuits per
board** (one RC channel each). All reach J2/J3 pads:
| ADC | GPIO | pad | other parts on the net | status |
|---|---|---|---|---|
| ADC1 | 41 | J3-19 | none | clean |
| ADC3 | 43 | J3-37 | none | clean |
| ADC4 | 44 | J3-38 | none | clean |
| ADC5 | 45 | J3-39 | R30 (DNP) to TL431 VREF option | clean while R30 stays unfitted |
| ADC6 | 46 | J3-40 | R31 (DNP) | clean |
| ADC7 | 47 | J2-39 | R29 2.2 kΩ series + D7 Schottky clamp to +3V3 (protected input) | good; use ~7.8 kΩ external R (total 10 kΩ); slight diode leakage |
| ADC2 | 42 | J3-21 | R33 5.1 kΩ to ~USB_BOOT (R32 10 kΩ pull-up, BOOT button SW1) | ≈15 kΩ pull-up, BOOT press pulls low; raw only, or remove R33 |

Suggested pairing (FPGA pins that are also RP2350 GPIOs → digital + analog per circuit):
27 (J3-9, GPIO 20) → ADC1; 25 (J3-5, GPIO 30) → ADC3; 23 (J3-6, GPIO 25) → ADC4; 19 (J3-7, GPIO 23) → ADC5;
18 (J3-8, GPIO 27) → ADC6; 11 (J2-19, GPIO 29) → ADC7 (J2-39); 20 (J3-12, GPIO 22) or 21 (J3-11, GPIO 26) → ADC2.
Spare digital-only: 9 (J2-22). Never: 26 (J3-10, tone), 35 (J2-18, clock), config SPI J3-1..4, LEDs J3-18/20/22,
power J3-35 (VBUS) / J3-36 (Vin).
Needs (each a user go-ahead): firmware round-robin over 7 ADC channels (~71 kS/s each) + per-pin digital
readout (+ RP2350 temperature); interlock S3/S4 extended to the chosen output pins (26/35 still forbidden);
a template with one grid per output (pins 27/25/23 top IO tiles, 18/19/20/21/9/11 bottom), tone fanned out;
simultaneous circuits interact physically (changes stage-7 choice 9). Parts: one RC per channel.

### 11.2 Firmware support (built 2026-11-27, offline)
All tone builds stream the ADC in round robin ADC1 (raw, GPIO 41) / ADC3 (RC, GPIO 43), 250 kS/s each,
by DMA into an 8 KB ring buffer (8.2 ms), summed in the wait loop; each segment reports both means in
0.1 mV as 6th and 7th fields; `adc_overrun=1` if the ring was
not drained within 7 ms (data possibly lost); `report=adc` puts the sum of ADC3 (RC) segment means after `pulses:`
(route A). Unwired, ADC1 reads noise. Rebuilt builds t0/t0d/t1/t1d: reproducible, safety net first,
PWM-on-GPIO-24 sites 0/0/1/1; host tests pass. **These builds differ from the t0d used for stages 1-2,
so stage 1a is re-run first (regression) before stage 3.**

### 11.3 Stage A (after wiring): analog sanity, armed build, tone pin 26 input designs
| Step | Design | Expected ADC mean | Proves |
|---|---|---|---|
| A0 | (before wiring, optional) any | noise, adc_overrun=0 | streaming works, no overruns |
| A1 | tone_const0 | ADC1 and ADC3 ≈ 0 mV | wiring, ADC zero |
| A2 | tone_const1 | both ≈ 3300 mV | full scale, polarity |
| A3 | tone_pass, 1 kHz then 10 kHz | both ≈ 1650 mV mean (raw ADC1 noisy sample-to-sample, ADC3 smooth) | integrator; compare with digital high time |
| A4 | tone_inv | ≈ 1650 mV | — |

### 11.4 Interaction with iCEFARM's VarMax (`variance`) state (2026-11-27)
VarMax reads ADC input 1 = GPIO 41 = J3-19 (written for RP2040 where ADC1 = GPIO 27); on an unmodified
board it measures a floating pad (noise). Wiring J3-9 → J3-19 makes VarMax read FPGA pin 27, but an RC
on that path would smooth away the changes VarMax rewards. **Adopted 2026-11-27:**
J3-9 → J3-19 **plain wire** (raw ADC1: VarMax works as intended; raw analog channel for us) **and**
J3-9 → 10 kΩ → J3-37 (ADC3, GPIO 43) with 100 nF J3-37 → J3-31 (GND) as the tone-task integrator. Both
ADC pins are inputs only. Tone firmware change: read ADC3 (and optionally ADC1) instead of ADC1.
- **Confirmed on hardware 2026-11-27** (board C47D0549D1C3DCA2, `firmware/varmax_test.py`, raw samples
  requested): pin 27 constant low, constant high and toggling at 1.5 MHz (ring16) all gave mean ADC
  reading 54 counts (~44 mV), range 50-82, fitness 0.56-0.71. The fitness does not depend on the circuit.

**Stage 3 (hardware, 2026-11-27, armed `tone_t1d`, ring16 loaded = pin 26 input), after the user approved
armed runs:** regression first — stage 1a with the rebuilt disarmed `tone_t0d` (ADC streaming added):
1,499,969 (−21 ppm, in band; the ADC buffer drain at the window start shortens it by ~20 µs). Then
3a 1 kHz loopback 1,000; 3b 10 kHz 9,999; 3c A100 ms + B100 ms 1,100 — all pass, health checks 4/4.

**Stage 4 (hardware, 2026-11-27, armed `tone_t1d`, 1 kHz tone into pin 26, 1 s):** 4a passthrough clk on
999 edges; 4b passthrough **clock off** 999; 4c registered sampler 999; 4d high time: const1 999,956 µs,
const0 0, passthrough 499,998 µs (50.000 % of the window). All pass; health checks 4/4. The steady
"999" is one edge lost at the window start (same ~20-40 µs window shortening as in stage 3).

**Stage 5 (2026-11-27):** iCEFARM worker image `bmc/icefarm:v2-tone` = base + pulsecount_v2 + `tone` state
(`patches/icefarm_pulsecount_v2/ToneState.py`, firmware `tone.uf2` = tone_t1d 35f0cc04, env `ICEFARM_TONE`).
Pre-checks (no reservations, all available, no client activity 30 min), dry-run (only icefarm-worker-1
recreated), rollback file `compose.override.rollback-v2.yml` dry-run (image tagged
`bmc/icefarm:rollback-pulsecount-v2` = d41685d5). Applied 21:32; all 8 boards flash → test → available in
11 s, 0 errors; pulsecount health check 1/1; pulsecount_v2 3/3 (30/30 channels).
5b via `tone/tone_client.py` (prepends the T header; S4 client check before sending):
- passthrough A500/B500 ms: edges 501 / 4,999 = tone edges; high 50.00 % in both; no ADC overrun.
- const1 / const0: 100 % / 0 % high, 0 output edges (tone still running: 501 / 5,000 tone edges).
- passthrough, Thompson policy C (10 × 500 ms): segment order matches; Thompson fitness 0.00000.
- discovery.bin via the tone state: `rejected interlock pin26_PINTYPE_4`. Health check after: pass.
Notes: a 1 kHz segment followed by a switch lasts ~1 ms longer (switch at the end of the current
period; actual durations reported). Unwired ADC1/ADC3 float at ~0.757 V (analog mode, pulls off).

**Stage 6 (hardware, 2026-11-27, `tone` state, Thompson policy C sequence BBAAAABBAB, seed 6):**
Detector `tone/detector.py` → `build/tone/det_k10.bin` (30 nodes: synchroniser + edge pulse, divider-chain
prescaler ticking every 1024 clocks, saturating tick counter 0..4 cleared on each edge, out <= c2 at each
edge). Offline: scaled copy (tick 8 clocks) pin-level sim == model exactly (out 0 % fast / 100 % slow);
real design 0 contention, S3+S4 accept, pin-level sim of a 10 kHz → 1 kHz switch (60k cycles) == model;
model: rises 0.5 ms after a switch to 1 kHz, falls 50 µs after a switch to 10 kHz.
| Circuit | Thompson fitness | high 1 kHz | high 10 kHz |
|---|---|---|---|
| detector, clock on | **0.99962** | 0.9991, 1, 1, 1, 0.9991 | 0 ×5 |
| detector, clock off | 0.00000 | 0 | 0 |
| const1 / const0 | 0.00000 / 0.00000 | 1 / 0 | 1 / 0 |
| passthrough / inverter | 0.00002 / 0.00001 | 0.5 | 0.5 |

The 0.9991 segments are 1 kHz segments preceded by 10 kHz (the predicted ~0.45 ms detection lag). No ADC
overruns; health check after: pass. Conclusion: the task is solvable with the clock, the measurement and
Thompson's fitness work on hardware, trivial circuits score ~0, and without the clock the clocked
solution fails (the stepping-stone logic holds).
