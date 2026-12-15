# timing/bram/ — writing selected parts of the block RAM, and evaluation loops on the RP2350 (WORKLOG item 15)

**What this folder is.** The design note and first measurements for WORKLOG item 15: how fast can selected parts of
the FPGA's block RAM (BRAM) be changed between evaluations, and can the evaluation loop run on the board's RP2350 with
the PC used only now and then? The baseline is item 14 ([`../README.md`](../README.md)). Today every evaluation sends the
whole 104,090-byte bitstream over USB (175 ms), then the RP2350 programs the FPGA (24 ms) and measures. **Measured
results (M1, M2) are in the next section;** the design note that led to them follows.

| File | What |
|---|---|
| [`bram_layout.py`](bram_layout.py) | finds which bytes of a `.bin` hold the BRAM contents (IceStorm only, no hardware); `--write` stores them as `src/bgm/data/bram_layout.json` |
| [`loader/`](loader/README.md) | M3: the BRAM loader — a design that writes block RAM while it runs, over the stream pins; simulation, build, hardware trial |
| [`patch_trial.py`](patch_trial.py) | the hardware trial of firmware version 4: `s8` (interlock test on the disarmed build), `measure` (patch uploads and the RP2350-only loop, M1 + M2), `report` |

## Measured: patch uploads (M1) and the RP2350 alone (M2) — board E, 2026-12-14
Firmware clocked-digital-stream **version 4** (`firmware/clocked-digital-stream/patch.h`) keeps a *base* bitstream —
the last full upload that passed its interlock — and accepts a *patch* instead of a bitstream: only the bytes that
differ, rebuilt on the board and refused unless their CRC-32 matches what the PC verified. Its bench command makes
the RP2350 change block-RAM contents itself, fix the bitstream's checksum, check and reprogram the FPGA, again and
again. Before any evolved bitstream reached it, the disarmed build passed the interlock test (rule S8): 16/16
deliberately bad full bitstreams and patches refused, good ones accepted. Data: [`../data/2026-12-14_patch_board_E/`](../data/2026-12-14_patch_board_E/RESULTS.md).

**Per circuit, digital stimulus 4,096 cycles at 1 MHz (medians):**

| Upload | Per circuit, batch of 16 | One circuit alone | USB write | Patch rebuilt on the RP2350 | FPGA programming | Write → result |
|---|---|---|---|---|---|---|
| full bitstream (104 kB, as today) | **0.231 s** | 0.285 s | 183 ms | — | 23.6 ms | 220 ms |
| **patch, random circuit** of the standard fabric (≈ 1 kB) | **0.061 s** | 0.085 s | 8 ms | 7.4 ms | 23.6 ms | 45 ms |
| patch, 2 BRAM bytes | 0.063 s (batch of 6) | — | 5 ms | 7.4 ms | 23.6 ms | 44 ms |
| patch, one block RAM (512 bytes) | 0.063 s | — | 7 ms | 7.4 ms | 23.6 ms | 45 ms |
| patch, all BRAM (15,360 bytes) | 0.083 s | — | 33 ms | 7.4 ms | 23.6 ms | 70 ms |

**The RP2350 alone** (bench, 100 iterations each, firmware timers, medians):

| Per iteration | Change BRAM | Checksum | Interlock | Program FPGA (+ check CDONE) | Stream 4,096 cycles | Total |
|---|---|---|---|---|---|---|
| 0 bytes changed | 0 µs | 1.34 ms | 4 µs | 23.58 ms | — | **24.9 ms** |
| 512 bytes (one block RAM) | 42 µs | 1.34 ms | 4 µs | 23.58 ms | — | 25.0 ms |
| all 15,360 bytes | 1.23 ms | 1.34 ms | 4 µs | 23.58 ms | — | 26.2 ms |
| 512 bytes + the digital evaluation | 44 µs | 1.34 ms | 7 µs | 23.60 ms | 4.40 ms | **29.4 ms** |

What this shows:
1. **Patch uploads make a digital evaluation 3.8× faster** (0.231 → 0.061 s per circuit on one board), with no change
   to what is evolved or to the safety checks: the PC still verifies every complete bitstream, the board rebuilds
   exactly those bytes and runs its interlock on them. Nine boards would reach ≈ 7 ms per circuit — then the PC's
   compile and safety check (≈ 42–56 ms per circuit in one process) is the limit by far.
2. **FPGA programming costs 23.6 ms whatever the content** (min–max 23.58–23.67 ms over 600 loads): the floor of any
   evaluation that changes the configuration, BRAM included — the iCE40 cannot be partly reconfigured.
3. **The RP2350 alone runs ≈ 40 evaluations per second per board** (24.9 ms per reprogram; 29.4 ms with a 4,096-cycle
   digital evaluation) — 8× the full-upload loop. Changing BRAM there costs microseconds to 1.2 ms.
4. Remaining overheads, both removable later: rebuilding a patch takes 7.4 ms (a software CRC-32 over the whole
   104 kB; the RP2350's DMA sniffer computes CRCs in hardware), and the checksum 1.3 ms (likewise). The worker's
   per-evaluation turn-around adds ≈ 15 ms in batches (0.061 s per circuit vs 45 ms write → result).

## In production since 2026-12-15 (the user's decision), and the analog option
- **Digital:** the `clocked-digital-stream` state flashes version 4 and bgm's digital backend uploads patches by default
  (`backend.params.upload: full` switches them off). Check through bgm's own backend (48 random circuits, delay-line
  stimulus, board E): patches and full uploads both give 44/48 outputs equal to the simulator bit for bit; the other 4
  circuits give a different output on every run with either upload (oscillating circuits), so patches reproduce full
  uploads exactly ([`../data/2026-12-15_model_check_board_E/`](../data/2026-12-15_model_check_board_E/model_check.json)).
- **Analog:** timed-analog-measurement **v5** (the same `firmware/common/patch.h`) in the state
  `timed-analog-measurement-patch`; bgm's analog backend uses it with `upload: patch` (default stays `full`). Board E
  ([`../data/2026-12-15_patch_analog_board_E/`](../data/2026-12-15_patch_analog_board_E/RESULTS.md)):

  | Analog, per circuit | Full upload | Patch | Gain |
  |---|---|---|---|
  | 2 ms windows, batch of 16 | 0.219 s | **0.049 s** | 4.5× |
  | 1.1 s windows (0.1 s lead + 5 × 200 ms), batch of 8 | 1.314 s | **1.151 s** | 12% |

- Both disarmed builds passed the interlock test S8 first (digital 16/16, analog 14/14).
- **Parallel compiling** (also the user's decision): the backends compile in their worker processes, one per CPU up to
  4 — 36.8 → 9.9 ms per circuit ([`../compile_parallel.py`](../compile_parallel.py)). With patches, nine boards take
  ≈ 7 ms per digital circuit, so the PC and the boards are now close.
- **A USB receive hang found and fixed** (2026-12-15): the boards receive in 512-byte USB transfers, which end early
  only on a short packet. An upload whose length was a multiple of 64 bytes but not of 512 (an analog patch of 1,280
  bytes) left its last 256 bytes in the board's buffer; the firmware timed out, the worker re-flashed the board and
  retried, forever. bgm now adds one space before the header's newline of such an upload (`usb_payload`; every header
  parser skips spaces). The same could have hit a full upload whose header has an unlucky length (journal 31).

## Measured: block RAM written while the design runs (M3) — board E, 2026-12-14
The BRAM loader ([`loader/`](loader/README.md)) writes and reads all 30 block RAMs at run time over the stream pins only
(clock 35 and data 26 in, 27 out) — no new pins for the RP2350 to drive, no interlock change, the existing stream
firmware. Its bitstream (30 block RAMs, 477 LUTs) passes S3 and S4. Data:
[`../data/2026-12-14_loader_board_E/`](../data/2026-12-14_loader_board_E/RESULTS.md).

- **Correct at every stream clock rate:** 3,000 of 3,000 random words, written to random places in the 30 block RAMs
  and read back in the same stream, at 125, 250, 500 kHz and 1 MHz.
- **Speed at 1 MHz:** 31 clock cycles per written word = **33 µs on the board (30,000 words/s, 60 kB/s)**; 44 µs end
  to end including the longer result line. That is **5× the lab's UART memory controller** (115,200 baud: 0.17 ms per
  word, 5,700 words/s) on the pins we already have.
- **When it pays:** a run-time write of up to ≈ 700 words (≈ 1.4 kB, under 3 of the 30 block RAMs) costs less than
  one reprogram (23.6 ms); and it keeps the circuit running — its state is not reset. More than that, or a change of
  the fabric itself, is faster as a patch + reprogram (M1/M2).
- **Faster still** would need a faster stream clock (see *Not pursued* below).

## Not pursued (the user's decision, 2026-12-15)
The user decided not to pursue these two for the increased complexity at a marginal performance increase:

- **A faster stream clock** (above 1 MHz). The stream firmware offers 125 kHz … 1 MHz; its PIO could clock the FPGA at
  several MHz, and the loader is timed by nextpnr for 43 MHz. It would shorten only (a) the stimulus of a digital
  evaluation (4,096 cycles: 4.4 ms at 1 MHz, of ≈ 45 ms per patched evaluation — at most ≈ 10%) and (b) run-time
  block-RAM writes with the loader (33 µs per word at 1 MHz, ≈ 3 µs at 10 MHz; it matters only for thousands of words
  per evaluation). Costs: a firmware change, and evolved circuits would run at a rate where long paths through the
  evolved logic may not settle within a cycle, so hardware could stop matching the simulator bit for bit (at 1 MHz it
  does).
- **Hardware CRCs on the RP2350** (its DMA sniffer). Rebuilding a patch spends 7.4 ms on a software CRC-32 over the
  whole 104 kB and the bench 1.3 ms on the bitstream's CRC-16; the sniffer would cut both to well under a millisecond,
  saving ≈ 8 ms of ≈ 45 ms per patched evaluation (≈ 15%). Costs: DMA set-up in two firmwares and a second
  implementation of the checks that must agree with bgm byte for byte.

## Background: what the UP5K's block RAM is
The iCE40UP5K has 30 block RAMs of 256 words × 16 bits (15,360 bytes together) and 4 larger single-port RAMs
(SPRAM, 4 × 16K × 16 bit). Today's bgm templates use none of them. Evolution could use BRAM in three ways: as
settings that a fixed circuit reads (for example the weights of a CTRNN, see `ctrnn/`), as stimulus or lookup tables,
or as evolved contents in their own right.

## Finding 1: BRAM contents are a fixed, contiguous block at the end of the bitstream (measured, no hardware)
`bram_layout.py` unpacks a bitstream, sets every BRAM bit and packs it again. All 30 block RAMs are the bytes
**88,646–104,081** of the 104,090-byte `.bin`: 8 runs of 1,280 or 2,560 bytes, separated by a few command bytes. Bytes
104,085–104,086 are the checksum. Everything before byte 88,646 is logic, routing and IO configuration.

So changing BRAM contents in a bitstream is a plain byte edit at known offsets. The RP2350 can do it without IceStorm,
as long as it also updates the checksum. The firmware already keeps the whole bitstream in its RAM (`bitstream[]` in
`firmware/clocked-digital-stream/main.cpp`; the RP2350 has 520 kB).

## Finding 2: the iCE40 cannot rewrite BRAM through its configuration port without a full reconfiguration
The iCE40 has no partial reconfiguration. A configuration always starts with a reset (CRESET), which clears the whole
configuration memory, and after "configuration done" the port ignores further data. *Warm boot* only switches between
up to four complete images stored in flash. (The memory-controller repo below shows warm boot on the HX1K only.) So
there are just two ways to change BRAM:

- **(a) Patch and reprogram:** edit the bytes, then reprogram the whole FPGA (≈ 24 ms, measured). The circuit starts
  from a clean reset, as it does today.
- **(b) Write at run time:** a small *loader* circuit in the fabric writes BRAM while the design runs. There is no
  reprogramming, but the evolved circuit keeps its state between updates.

## Finding 3: run-time writes, as measured by our lab's `ice40_memory_controller`
[evolvablehardware/ice40_memory_controller](https://github.com/evolvablehardware/ice40_memory_controller) is a Verilog
UART memory controller for exactly (b). The data path is PC → USB → RP2350 → UART at 115,200 baud → the controller
in the FPGA → BRAM or SPRAM. The controller runs on the 48 MHz clock that the RP2350 drives into pin 35. A command is
1 byte (BRAM or SPRAM, read or write, block number), then the address (1 byte for BRAM, 2 for SPRAM), the size − 1,
and the 16-bit words. The repo's notebooks record these means for the pico2-ice (UP5K), with random transfers of
1–25 words:

| Operation | Mean time per operation (µs), pico2-ice | What it measures |
|---|---|---|
| BRAM write | 1,239 (implicit BRAM) / 1,292 (explicit) | until the PC's `serial.flush()` returns, i.e. the bytes reached the RP2350, **not** until they are in BRAM |
| BRAM read | 2,847 / 2,869 | the full round trip: command out, words back over UART |
| SPRAM write / read | 1,280 / 2,977 (implicit) | as above |

The read times match what the UART allows. At 115,200 baud a byte takes 86.8 µs (10 bits), and a 13-word read moves
3 + 26 bytes, which is 2.5 ms, plus the USB trip. So the true write rate is also set by the UART: **≈ 11.5 kB/s, or
≈ 5,700 words per second.**

| Run-time write (UART at 115,200 baud) | Bytes on the wire | Time |
|---|---|---|
| 1 word | 5 | 0.43 ms |
| one block RAM (256 words) | 515 | 45 ms |
| all 30 block RAMs | 15,450 | 1.34 s |

At this baud rate a run-time write beats reprogramming (24 ms) only for updates under ≈ 275 bytes (≈ 135 words).
With the same 48 MHz clock the UART could run about 26× faster (3 Mbaud, 16 clock cycles per bit). A PIO-driven
parallel or SPI link would be faster still, reaching microseconds per word. Either needs new firmware and a new
fabric design.

## What this means for our evaluation loop

| Path | Board time for a BRAM change (before measuring) | Circuit state | New firmware | Safety work |
|---|---|---|---|---|
| today: full bitstream over USB | 175 + 24 ≈ 200 ms | reset | — | — |
| **(a) patch on the RP2350, PC sends only the changed bytes** | USB for the patch (1 kB ≈ 2 ms) + 24 ms | reset | a "patch" command | small (below) |
| **(a′) RP2350 changes BRAM itself, no PC** | ≈ 24 ms | reset | patch + a generator on the RP2350 | small (below) |
| (b) run-time loader, UART 115,200 | 0.4 ms per word, 45 ms per block | kept | loader firmware and template | larger (below) |
| (b) run-time loader, fast link | µs per word | kept | new firmware and template | larger |

**A side result for the current work: delta uploads.** Route (a) is not limited to BRAM. A compiled genome of the
standard fabric differs from its template in about 1,044 bytes (item 16). If the board keeps the template and the PC
sends only the differing bytes, the 175 ms transfer shrinks to a few milliseconds. Digital evaluations would then drop
from ≈ 0.20 s to ≈ 0.03 s per board (24 ms programming + the measurement), with no change to what is evolved.

## Safety (binding: [safety checks](../../docs/guide/safety-checks.md))
- **(a) with the PC in the loop.** The PC still builds the complete bitstream and checks it (S3 + safety mask, or the
  full S4 check), then sends only the difference. The firmware applies it to its copy and runs its interlock (S3) on
  the whole patched buffer before programming, as now. One catch: **BRAM bytes lie outside today's safety masks**
  (block-RAM tiles are not an allowed bit kind), so every BRAM change would fall back to the 2.9 s full check. Allowing
  BRAM *data* bytes in the mask is a change to the safety code, which needs the user's approval. The argument for it:
  BRAM contents are data the fabric reads. They are not configuration of any IO cell, so they cannot make pin 26 or 35
  drive.
- **(a′) without the PC.** The firmware would accept only changes inside the BRAM byte ranges above (plus the
  checksum), and still run S3 on every result. Then the pin configuration is the PC-verified bitstream's, byte for
  byte.
- **(b)** The loader needs RP2350-driven FPGA pins. In the memory-controller design these are pin 9 (UART into the
  FPGA) and pin 23 (reset), besides the clock on pin 35. Every such pin must be added to `interlock.json`, to S4's
  allowed inputs and as input-only to every template. All masks must then be rebuilt, and the new firmware must
  refuse a deliberately bad bitstream before use (S8). Pins 9 and 23 must also not collide with pins that our
  multi-output firmware reads.

## Proposed measurements (each needs the user's go-ahead before any firmware build or board use)
1. **M1 — patch and reprogram (route a), one board, via iCEFARM.** A variant of the `clocked-digital-stream` firmware
   with a *patch* command: it keeps the last bitstream, applies a list of (offset, bytes) changes, checks the checksum
   and S3, reprograms and evaluates. The method would be item 14's. It would measure the patch transfer against its
   size (2 bytes, 1 kB fabric delta, one block RAM, all 15 kB of BRAM) and whether programming time depends on
   content, giving the per-evaluation floor.
2. **M2 — the RP2350 alone (route a′).** The same firmware writes new BRAM contents itself and reprograms
   1,000 times, giving the loop's floor with no PC at all.
3. **M3 — run-time writes (route b), only if a use needs updates without a reset** (for example CTRNN weights while
   the network runs). First the memory controller as published, on one board, to reproduce the numbers above. Then a
   faster link. This needs a new iCEFARM firmware state, a template with the loader, and the safety steps above.

M1 needs a small firmware change and an iCEFARM image update for one board. M2 builds on it. The BRAM-in-mask change
is needed before BRAM evolution can use the fast safety check.
