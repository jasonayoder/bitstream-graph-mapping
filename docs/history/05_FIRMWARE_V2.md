# Firmware v2 (pulse_count_v2): design, safety net, variants, routes, trial status

Folder: `firmware/`. Plan + results: `../FIRMWARE_TEST_PLAN.md`. Route B patch: `../patches/icefarm_pulsecount_v2/`.

## Why
The deployed pulse firmware has a 999–1000 ms window, one channel (GPIO 20), no settable window, and
no inputs. v2 = Option C: an exact window, a settable window length (faster evaluations), and multiple
channels. Option D (reciprocal timing) and inputs or stepped clock are future work.

## Toolchain
- `firmware/build.sh` builds the private image `bmc-pico-fw-builder` from `firmware/Dockerfile`, a copy of
  iCEFARM's firmware-builder stage: ubuntu:noble-20251013, gcc-arm-none-eabi, pico-ice-sdk @ `e5f71da`.
  It doesn't touch the running iCEFARM containers.
- Its build of the unmodified pulse firmware (`firmware/pulse_count_orig`) is **byte-identical to the
  deployed binary except the 2-byte build date**, so the toolchain is confirmed.
- Outputs go to `firmware/out/`: `deployed_pulse_count.uf2` (backup of the live file, SHA 94f27e70…),
  `bitstream_over_usb.uf2` (rebuild), and `pulse_count_v2_{s0,s1,s2,s3,s1w,s2a}.uf2`.

## v2 source: `firmware/pulse_count_v2/main.cpp` (one source, compile-time variants)
- Unchanged from the original: USB init, the 104,090-byte protocol, status lines, LEDs, FPGA loading.
- Result line always starts `pulses: N` (GPIO 20), so the existing worker parser works.
- **Safety net (all variants)**: `watchdog_enable(3000 ms)` at the top of main, fed in every loop.
  On boot, if `watchdog_enable_caused_reboot()` → `reset_usb_boot(0,0)` (ROM bootloader).
  Verified in the disassembly: these are the first calls in main. **Proven on hardware**: 32 hang →
  bootloader → iCEFARM re-flash cycles, all recovered.
- Recovery test hook: the line `H\n` sent instead of a bitstream → hang on purpose.
- **Doc correction:** in s3/s3d the W window is *sticky* (it stays until the next W line), not "default 1 s
per bitstream"; s3e (`FEAT_WINDOW_ONESHOT=1`) resets it to 1 s after each measurement.
- `W<us>\n` header line (1 ms – 10 s): sets the window when FEAT_HEADER_W is on (otherwise
  "Window header ignored").
- Exact window: all counters reset, enabled in sync (`pio_enable_sm_multi_mask_in_sync(pio1, m0, m1, m2)`),
  start time read with `time_us_64()`, hardware alarm (`add_alarm_at`) stops them, measured window
  reported as `window_us`.
- Channels (PIO GPIO base 16; GPIO 21 and the FPGA SPI/CRESET/CDONE pins are never touched):
  FEAT_CHANNELS 1 = {20}; 4 = {20,23,25,26} (one PIO block); 10 = {20,22,23,25,26,27,28,36,37,38}
  (layout 0/1; **wrong**: 36-38 are not wired to the FPGA). FEAT_LAYOUT=2: 10 = {20,23,25,26 | 28,24,29,30 | 22,27}
  on pio0 (base 16) | pio2 (base 16) | pio1 (base 0, SM0-1 only) = the measured map
  (pio0, pio1, pio2). Reported as `ch: 20=N ...`.
- PIO programs: `pulse_count.pio` (pin-relative, v2) and `pulse_count_gpio20.pio` (original, used by s0).

| Variant | Window | Header W | Channels | Status |
|---|---|---|---|---|
| s0 | original ms window | – | GPIO 20 (original code) | **PASS** 8/8 |
| s1 | exact | – | 1 | **PASS** 8/8, ±0.0005 % |
| s1w | exact | yes | 1 | **PASS** 8/8 (step 5c) |
| s2a | exact | – | 4 (one PIO block) | **PASS** 8/8, ±0.0005 % (step 5a) |
| s2 | exact | – | 10 (3 PIO blocks) | **FAIL** 0/8, all 0 pulses (step 5b) |
| s3 | exact | yes | 10 | **FAIL**: all results 0 pulses (runs were fast, so the window was applied) |
| s2b | exact | – | 8 (pio0+pio2, layout 1) | **PASS** 8/8 |
| s2c | exact | – | 10 (layout 1, pio1 shared at base 0) | **PASS** 8/8 = the fixed 10-channel design |
| s2x | exact | – | 5 (pio1 base 16, negative control) | hangs in loader -> watchdog loop (expected) |
| s2cr1-9 | exact | – | as s2c, reports channel k | discovery reads; showed 36-38 unconnected, 4 pins mis-mapped |
| s2d, s2dr1-9 | exact | – | 10, **layout 2** (GPIO 20, 22-30) | **PASS**: all 10 channels 20/20 on the discovery design |
| s3d | exact | yes (sticky) | 10, layout 2 | W tests 8/8, but a header-less bitstream after W10000 got 10 ms (bug) |
| **s3e** | exact | yes (one-shot) | 10, layout 2 | **PASS 10/10 — use this** (now bundled in the route B patch) |

**Root cause (found in pico-ice-sdk source, confirmed on hardware 2026-11-26):** on pico2-ice,
`ice_cram_open()` passes the FPGA SI pin (GPIO 4) as MOSI. GPIO 4 is not a hardware SPI TX pin, so
`ice_hal_spi_init()` sets `is_pio = true` and **every bitstream upload runs on a PIO state machine**
(`pio_state_machine_init()` in `src/pico-sdk_ice_hal.c`: tries pio1, then pio0, never pio2). It needs a
block with one free SM, room for its program and **GPIO base 0** (its pins are 4 and 6). In SDK 2.1.1,
`pio_sm_set_config()` silently returns `PICO_ERROR_BAD_ALIGNMENT` for pins < 16 on a base-16 PIO,
because the asserts are compiled out.
- s2/s3: pio0 and pio1 had all 4 SMs claimed (and pio1 had base 16), so the loader returned `-EIO`, the
  FPGA was never configured, and every count was 0.
- s2a/s1/s0: pio1 untouched, so loading worked.
- s2x (negative control: pio1 has free SMs but base 16): the loader picks pio1, its config is silently
  dropped, the CRAM write blocks, and the watchdog fires. A hang loop, not zeros, but the same cause.
- Fix (s2c; superseded by layout 2, because 36-38 turned out not to be FPGA pins): pio0 (base 16) GPIO 20/23/25/26, pio2 (base 16) GPIO 28/36/37/38, pio1 (**base 0**)
  GPIO 22/27 on SM0-1, which leaves SM2-3 and program space for the loader. 10 channels, 8/8 pass.
  Rule: **never change pio1's GPIO base and never claim more than 2 of its SMs; keep pio0 likewise
  usable or leave pio1 free.**
The earlier note "the SDK does NOT use PIO" was wrong: the FPGA loader does.

## Route B — APPLIED 2026-11-27
`pulsecount_v2` state with s3e on the iCEFARM worker; first run 30/30 (all 10 channels, 1 s and 100 ms
windows, `window_us` returned). Details and rollback: `patches/icefarm_pulsecount_v2/APPLY.md`.

## Route A: temporary file swap (`firmware/route_a.py`) — used for the trial; no longer needed
`status` / `run <variant> -- <pulse_run args>` / `restore`. It refuses to act if the container file is
unknown. It installs the variant, runs the client, then always restores and verifies the SHA (including on
Ctrl-C). The worker returns only `pulses`, so `window_us` and `ch:` are not visible through route A.
Test sets: `firmware/make_fwtests.py` → `build/fwtest/`:
- `stage0.json`, `stage1.json`, `stage2_gpio20.json` (ring16, mod50, fn_xor, lfsr8);
- `recovery.json` (the `H` file);
- `recovered.json` (ring16 health check);
- `stage3.json` (`W100000` / `W10000` prefixed files).

## Route B: proper `pulsecount_v2` option — APPLIED 2026-11-27 (now part of worker image `bmc/icefarm:v2-tone5`; see APPLY.md)
(History below as written before applying.)
A thin overlay image `bmc/icefarm:pulsecount-v2` (built and import-tested offline) on top of the running
image. It adds `PulseCountV2State.py` (parser returns `{"pulses", "window_us", "ch"}`), one line in
`Config.py` (`ICEFARM_PULSE_COUNT_V2`), one import in `reservable/__init__.py`, and the v2 firmware.
Apply: `docker compose -f ~/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml -f compose.override.yml
up -d --no-deps worker` (restarts the worker only; boards get re-flashed to default). Rollback: the same
without the override. Client: `firmware/icefarm_v2_client.py` (`PulseCountV2Client`,
`evaluateBitstreams(paths, window_us=...)`). (Bundled firmware was later replaced by s3e; apply/rollback commands
now need `-p icefarm` — see APPLY.md.)

## Risks if you're remote
A firmware cannot brick the RP2350 (the bootloader is in ROM). The real risk was a hang before USB, and
the watchdog net covers it (proven). Whether the USB hubs support per-port power switching (uhubctl)
is unknown. Route B restarts the worker (all users are interrupted briefly).
