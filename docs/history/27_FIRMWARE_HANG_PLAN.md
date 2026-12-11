# 27 Firmware hang during long held-out measurements — evidence and debugging plan (2026-12-11)

Status: **plan** (nothing below the "Plan" heading has been run yet). Context: [26](26_PULSECOUNT_TASK.md) (validation of
the oscillation MAP-Elites archive on board I).

## What happened
Three times during `tools/validate_archive.py` (stimulus: 100 ms lead + 10 × 500 ms windows, tone3 firmware, board I) the
worker uploaded a bitstream and never got a result: 2026-12-10 ~22:3x (batch of ranks 224–239, the iCEFARM client gave up
after its 120 s `result_timeout` → `EvaluationFailed`), 23:47 (rank 253) and 2026-12-11 00:24 (rank 391). Each time the
board stayed `flashing_default` after the reservation ended until `docker restart icefarm-worker-1`; all 9 boards passed
the health check afterwards. The rerun of ranks 224–239 passed. Genomes: `results/2026-12-10_qd_oscillation_boardI/hang_elite_rank{253,391}.json`.

## Evidence collected offline
1. **The firmware was alive, not crashed.** After each hang the board still enumerated as our firmware (`1209:b1c0`,
   two CDC ports), and after the worker restart it accepted the 1200-baud "reboot to bootloader" signal at once — that is
   handled by the firmware's own USB stack (`tud_task`). The hardware watchdog (3 s, then ROM bootloader) never fired.
   So the firmware kept feeding the watchdog **and** servicing USB, but sent no result line.
2. **The worker waits forever** for a result: `Reader.waitUntilPulse()` has no timeout; non-result lines are ignored and
   not logged; no `Exception during read` / `Watchdog timeout` line appears anywhere in the worker log (160k lines). No
   re-enumeration was logged (a reset of the RP2350 would have broken the serial port → logged exception).
3. **The two genomes are "almost always high" outputs, not slow oscillators:** in training both kept pin 27 high for
   99.9 % of each window (`high_us` 199,846 of 200,000) with 1,000–3,800 very short low glitches per second (their
   "frequency" is the glitch rate). Each was evaluated once in training (5 × 200 ms) without problems.
4. **The trait is common, the hang is rare:** 323 of the 591 elites have duty > 0.99; 192 of them validated fine.
   Hangs: 3 in ~650 long (5.1 s) evaluations, 0 in 10,016 short (1.1 s) training evaluations. Not yet known whether a
   hang follows the genome (deterministic) or is a rare event that long evaluations of glitchy circuits make likely.

## Hypotheses
| | Hypothesis | Fits evidence? | Distinguishing test |
|---|---|---|---|
| H1 | Firmware stuck in a loop that services USB and feeds the watchdog (e.g. `wait_until` with a wrong deadline, `cdc_write_all` whose TX never drains, the header/bitstream receive loop) | yes (1) | debug breadcrumbs + evaluation deadline (D1, D2) |
| H2 | Result line sent but lost/corrupted on USB or not recognised by the worker's parser (line split, bad bytes, `str(bytes)` decoding) | yes (1, 2) | sequence number + checksum; worker logs every raw line (D3, W2) |
| H3 | Bitstream transfer incomplete (bytes lost), firmware waiting for the rest; its 2 s receive timeout should then print `Watchdog timeout` — does it? | partly | breadcrumb "bytes received"; raw-line log (D1, W2) |
| H4 | Electrical: glitch-rich circuits disturb the RP2350 supply (the die-temperature reading is already known to swing with FPGA activity) → a glitch detector / brown-out event or corrupted state | possible | reset-reason and glitch-detector registers; does it happen on unwired boards; ADC1 trace of pin 27 on board I (D4, R3) |
| H5 | PIO edge counter: reading a running state machine stalled on `wait` with a forced `mov`/`push` misbehaves for narrow glitches | unlikely (a blocking `pio_sm_get` would starve the watchdog) | non-blocking read with timeout + FIFO/stall flags in the breadcrumbs (D1) |
| H6 | Host/worker side only (thread race in `UploadState`/`Reader`, queue handling with batches of 16) | possible | same genomes in batches of 1 vs 16; worker raw-line log (R2, W2) |

## Plan
Steps marked **(hw)** use boards and need the user's go-ahead; **(image)** steps change the worker image and need it too.

**Phase 0 — offline (no hardware)**
- O1 Code review of every loop in `firmware/tone3_fw/main.cpp` that feeds the watchdog and calls `tud_task` (the
  candidates for H1); list what could make each one unbounded.
- O2 Decode and draw the two genomes (`tools/plot_twoin_circuit.py`); compare with mostly-high elites that validated fine
  (loops, cone size, which tiles drive pin 27).
- O3 Read the iCEFARM `Reader` byte handling (`str(data)[2:-1]`) for line-splitting or escaping pitfalls (H2).

**Phase 1 — make hangs harmless first**
- W1 **(image)** Worker overlay: a timeout in `Reader.waitUntilPulse()` (expected duration from the header + margin) that
  takes the existing `reboot()` path — a hang then costs one failed evaluation instead of a stuck board.
- W2 **(image)** Debug parser for the `tone` state that logs every raw line from the board (with timestamps).
- C1 bgm backend: treat a per-evaluation timeout as a failed evaluation (record it, skip the genome, continue), and the
  validation tool's batch timeout (done) as standard for long measurements.

**Phase 2 — characterise with the current firmware (hw)**
- R1 Replay each hang genome 30× with the held-out stimulus on board I, interleaved with controls (a validated mostly-high
  elite, a stable 10 MHz elite, constant 0/1), batch size 1, 60 s timeout per evaluation, at most 5 hangs per session
  (recovery: worker restart + health checks). Outcome: does the hang follow the genome, and how often?
- R2 Same with batches of 16 (as in validation) vs batches of 1 (H6), and with window lengths 5 × 200 ms, 10 × 500 ms,
  1 × 5 s (duration dependence).
- R3 Repeat on an unwired board (F) (board I's J3 wire puts pin 27 on an ADC pad) — board-specific or not (H4).

**Phase 3 — debug firmware `tone3d` (offline build, then image, then hw)**
- D1 Breadcrumbs: phase codes (header, bytes received, flash start/end, CDONE, counters start, segment i, snap, report)
  with timestamps in a RAM struct; PIO FIFO levels and stall flags; ADC/DMA state.
- D2 An evaluation deadline: if an evaluation exceeds its expected duration + 2 s, abort and send
  `tone: error timeout phase=… detail=…` — a parseable result, so the client sees the diagnosis instead of a hang.
- D3 A sequence number and checksum in every result line, and a heartbeat line every 250 ms during an evaluation
  (logged by W2).
- D4 The RP2350 reset reason, brown-out and glitch-detector flags at boot and in every result; on board I a short ADC1
  trace of pin 27 around the end of each window (shows what the glitches look like electrically).
- Run R1 with `tone3d`: the breadcrumb/timeout output localises the hang (H1/H3/H5), the sequence numbers and raw log
  settle H2, the reset/glitch flags settle H4.

**Phase 4 — fix and verify**
- Fix the cause in the firmware (→ `tone4`) and/or the worker (timeout stays in any case); host tests and the hardware
  regression stages; replay both genomes ≥ 50× with no hang; then validate the remaining 200 low-consistency elites as a
  soak test. Report the worker-side timeout upstream (iCEFARM issue list in STATUS).

Estimated effort: phase 0 ~1 h; phase 1 ~2 h + an image apply; phase 2 ~1–2 h of board time; phase 3 ~half a day;
phase 4 depends on the cause.
