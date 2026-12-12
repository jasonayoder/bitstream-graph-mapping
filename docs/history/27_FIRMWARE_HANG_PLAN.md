# 27 Firmware hang during long held-out measurements — evidence and debugging plan (2026-12-11)

Status (2026-12-11 evening): **reproduced** (see "Reproduced" at the end); phase 0 partly done (O1 firmware review).
**Update (late evening): cause found — the length of the result line, not the circuit; see [28](28_FIRMWARE_HANG_ROOT_CAUSE.md)
(raw-line log, both variants, fix candidate). H4 refuted; H7 not the mechanism.** Context: [26](26_PULSECOUNT_TASK.md) (validation of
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
Order: reproduce first (the baseline), observe, localise, fix, verify against the baseline; mitigation last.
Steps marked **(hw)** use boards and need the user's go-ahead; **(image)** steps change the worker image and need it too.

**Phase 0 — offline (no hardware)**
- O1 Code review of every loop in `firmware/tone3_fw/main.cpp` that feeds the watchdog and calls `tud_task` (the
  candidates for H1); list what could make each one unbounded.
- O2 Decode and draw the two genomes (`tools/plot_twoin_circuit.py`); compare with mostly-high elites that validated fine
  (loops, cone size, which tiles drive pin 27).
- O3 Read the iCEFARM `Reader` byte handling (`str(data)[2:-1]`) for line-splitting or escaping pitfalls (H2).

**Phase 1 — reproduce with the unchanged system (hw)** — the baseline every fix is judged against
- R0 Exact replay of what hung: the validation batches as they were sent (ranks 224–239, 240–255 with rank 253 at
  position 14, 388–391), current image and firmware, batch size 16, board I. Recovery per hang: worker restart + health
  checks; at most 5 hangs per session.
- R1 Each hang genome alone, 30× with the held-out stimulus, interleaved with controls (a validated mostly-high elite, a
  stable 10 MHz elite, constant 0/1), batch size 1, 60 s client timeout per evaluation.
- R2 Factors, only once R0/R1 reproduce: batch 16 vs 1 (H6); windows 5 × 200 ms vs 10 × 500 ms vs 1 × 5 s (duration);
  the bitstream sent just before (sequence effect).
- R3 The same on an unwired board (F) (board I's J3 wire puts pin 27 on an ADC pad) — board-specific or not (H4).
- If nothing reproduces in R0–R1: a soak test — the 323 mostly-high elites with the held-out stimulus (~1 h) — to measure
  the per-evaluation hang rate p. **The reproduction protocol and its rate define the verification:** with a reproducible
  genome (say ≥ 1 hang in 10) the fix must survive ≥ 50 replays; with only a rare rate p, zero hangs in ≥ 3/p long
  evaluations are needed for ~95 % confidence (p = 0.5 % → ~600 evaluations, ~1 h of board time).

**Phase 2 — observe without changing the code path under test**
- W2 **(image)** Debug parser for the `tone` state that logs every raw line from the board with timestamps (the firmware
  path stays identical; only the worker's logging changes). Rerun the reproducing protocol: was a result line sent at all (H2/H3)?

**Phase 3 — debug firmware `tone3d` (offline build, then image, then hw)** — only to localise a hang already reproduced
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

**Phase 4 — fix, verify against the baseline, then harden**
- Fix the cause (firmware → `tone4`, and/or worker); host tests and the hardware regression stages; rerun the exact
  reproduction protocol of phase 1 with the sample size it defines — the fix counts only if the baseline hang rate drops
  to zero there. Then validate the remaining 200 low-consistency elites as a soak test.
- Mitigation, applied only after the baseline is measured: a result timeout in the worker's `Reader.waitUntilPulse()`
  (takes the existing `reboot()` path, so a future hang costs one failed evaluation instead of a stuck board), and bgm
  treating a timed-out evaluation as skipped. This hides hangs, so it is not a fix and must not be in place while the
  reproduction or the verification runs (or the runs must count timeouts explicitly). Report it upstream (iCEFARM).

Estimated effort: phase 0 ~1 h; phase 1 ~1–2 h of board time (+1 h soak if needed); phase 2 an image apply + a rerun;
phase 3 ~half a day; phase 4 depends on the cause (verification as defined in phase 1).

## Progress (2026-12-11)
- **Worker log, re-read:** in every hang the board's last worker line is `uploading bitstream …` with no `waiting for result`
  after it — the worker never finished `_writeBitstream()`: it was blocked either in `Reader.waitUntilReady()` (waiting for
  the firmware's `Waiting for bitstream transfer` line) or in the serial `write()` (firmware not reading). So the bitstream
  logged at the hang (ranks 253, 391) was never loaded; the circuit on the FPGA at that moment was the previous one.
- **Firmware review (O1):** after each result (written with the blocking `cdc_write_all`), `IDLE`, `USB Connected :)` and
  `Waiting for bitstream transfer` are written with non-blocking `tud_cdc_n_write_str` into a 512-byte TX FIFO; whatever does
  not fit is silently dropped. A lost or truncated `Waiting …` line would leave the worker waiting forever (H7, new: a
  ready-line race). Not yet shown to happen.
- **R0 exact replay** (`tools/hang_repro.py exact`, `runs/hang_repro_exact`): the two hung batches re-sent as they were —
  20/20 ok, no hang.
- **Soak, constant 0** (`runs/hang_repro_soak`): 100 evaluations with a ~3 kB result line (50 × 20 ms) and 100 with a short
  one (1 × 1 s) — 200/200 ok. Caveat: the residue left in the TX FIFO after `cdc_write_all` is ≤ 512 bytes whatever the
  line length, so this did not stress H7 as intended; it does show that a quiet circuit + long lines is not enough.
- So far: 0 hangs in 420 evaluations after the fix of nothing (baseline ~3 in ~650 long evaluations of glitchy circuits) —
  consistent with a rare event (P(0 | rate 0.46 %) ≈ 0.4 for the 220 long ones), not yet reproduced.
- **Running:** R1 replay, 100 rounds × 6 conditions (the two hang genomes, a glitchy control, a steady 10 MHz control,
  constant 0/1), 600 held-out evaluations (~85 min). On a hang the tool now records the kernel state of every worker thread
  (a thread blocked in `write()` on the board's tty vs. all threads waiting) — which separates "firmware stopped reading"
  from "ready line lost" without changing any code under test.

## Reproduced (2026-12-11, R1 replay, board I, `runs/hang_repro_replay`)
600 held-out evaluations (100 rounds × 6 conditions, random order, one bitstream per call, unchanged image and firmware):
**4 hangs**, each recovered automatically (worker restart, 9/9 boards healthy afterwards). Hangs counted on the upload
that FOLLOWS each condition:

| Circuit evaluated just before | Hangs on the next upload |
|---|---|
| rank 391 (glitchy, mostly high) | **3 / 100** |
| rank 253 (glitchy, mostly high) | **1 / 100** |
| rank 203 (glitchy, mostly high — control) | 0 / 100 |
| rank 108 (steady 10 MHz) | 0 / 100 |
| constant 0 / constant 1 | 0 / 100, 0 / 99 |

- **The hang is caused by the circuit left on the FPGA, on the NEXT upload:** the evaluation of rank 253/391 itself returns a
  normal result; then the worker logs `uploading bitstream …` for the next one and never `waiting for result`. 4/200 after the
  two hang genomes vs 0/399 after everything else (Fisher exact p ≈ 0.01). Not all glitchy circuits do it (rank 203: 0/100).
- **The worker was waiting for a line, not blocked writing:** at every hang no worker thread was blocked in `write()` on the
  board's tty (kernel thread state) → the firmware kept reading; what never arrived is the `Waiting for bitstream transfer`
  ready line the worker waits for before sending.
- The validation-time hangs were attributed to the bitstream being *uploaded* (ranks 253, 391) by counting worker log lines;
  in the light of this result that count was probably off by one: the evaluation just before (253, 391) left the circuit on the FPGA.
- **Baseline for verification:** rank 391 → 3 % hang rate on the following upload. A fix must give 0 hangs in ≥ 100 uploads
  after rank 391 (rule of three, ~95 %); planned as 200 rank-391 / constant-0 pairs (~1 h).
- Remaining question (H7 vs H4): is the ready line lost because the non-blocking write drops it (a firmware race that these
  circuits make more likely, e.g. by slowing USB transfers) or because the running circuit disturbs USB electrically?
  Next tests: (1) worker raw-line log (observation only) — truncated vs missing line; (2) firmware variant that writes the ready
  line with the blocking `cdc_write_all`; (3) firmware variant that holds the FPGA in reset (circuit off) before reporting and
  waiting — if (3) removes the hangs and (2) does not, the running circuit disturbs the RP2350/USB; (4) the same replay on an
  unwired board (board I's J3 wire puts pin 27 on an ADC pad).
