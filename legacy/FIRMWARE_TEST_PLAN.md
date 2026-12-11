# Staged firmware trial plan (one board, incremental, remote-safe)

Board for every step: `C47D0549D1C3DCA2` (already ran 75/75 evaluations with the deployed firmware).
Each step needs an explicit go-ahead. Stop at the first unexpected result.

## Safety net in every stage (`firmware/pulse_count_v2/main.cpp`)
- The hardware watchdog (3 s) is enabled at the top of `main()` and fed in every loop.
- A hang or panic triggers a watchdog reset. The next boot detects it (`watchdog_enable_caused_reboot`)
  and reboots into the RP2350 ROM USB bootloader, never into the firmware again.
- iCEFARM flashes boards that appear in bootloader mode, so the board is recoverable remotely.
- Confirmed in the compiled binaries: the first three calls in `main()` are `watchdog_enable_caused_reboot`,
  `rom_reset_usb_boot` and `watchdog_enable`.
- USB setup and the bitstream protocol are unchanged from the deployed firmware, which the same Docker
  toolchain reproduces byte for byte.

## Route A mechanics (`firmware/route_a.py`)
- Swaps the pulsecount firmware file inside the running worker for one run only.
- Restores and checksum-verifies the original in a `finally` block, including on Ctrl-C.
- No iCEFARM restart.
- The worker only returns the `pulses` number, so stage 2's extra channel counts need route B.

| Step | Command (from the project folder) | Expect | Proves |
|---|---|---|---|
| 1 | `ICEFARM_SERIAL=C47D0549D1C3DCA2 REPEATS=2 python3 firmware/route_a.py run 0 -- build/fwtest/stage0.json` | 8/8 in [-0.1 %, 0] | Safety net is harmless; behaviour identical to today |
| 1b | `ICEFARM_SERIAL=C47D0549D1C3DCA2 REPEATS=1 .venv312/bin/python pulse_run.py build/fwtest/recovered.json` | 1/1 pass (original firmware) | Board returns cleanly to iCEFARM |
| 2 | `ICEFARM_SERIAL=C47D0549D1C3DCA2 REPEATS=1 python3 firmware/route_a.py run 0 -- build/fwtest/recovery.json` (client now caps itself at 45 s) | No result. The firmware hangs on purpose, the watchdog sends it to the bootloader, iCEFARM re-flashes it, and the client times out (~30 s) and ends the reservation, after which the default firmware is flashed. | |
| 2b | repeat 1b | 1/1 pass | **Remote recovery works** |
| 3 | `... route_a.py run 1 -- build/fwtest/stage1.json` | 8/8 within ±0.002 % | Exact hardware-timed window |
| 4 | `... route_a.py run 3 -- build/fwtest/stage3.json` | 4/4: 100 ms and 10 ms windows, pulses scaled, within ±0.02 % | Settable window (faster evaluations) |
| 5 | `... route_a.py run 2 -- build/fwtest/stage2_gpio20.json` | 8/8 within ±0.002 % | Multi-channel code doesn't disturb GPIO 20 |
| 6 | Route B (`patches/icefarm_pulsecount_v2/APPLY.md`): restarts the worker only. Then run the 10-pin discovery design (`build/route/manifest_discovery.json`). | every channel's frequency read back | GPIO <-> FPGA pin map; multi-output measurements |

Run 1b after every step. If 1b ever fails: the other 7 boards are unaffected. Check the iCEFARM debug
panel (http://localhost:8080; it has reboot / end-reservation actions). A board stuck in a state the
watchdog can't catch would need a power cycle or a BOOTSEL press.

Step 2's possible side effect: while the reservation lasts, iCEFARM resends the queued "H" file after
each re-flash, so the hang/re-flash cycle can repeat until the client's 30 s timeout ends the reservation.
That's a few extra flash writes on one board. If you'd prefer to skip step 2, the watchdog path still
exists; it's just untested.

## Results (2026-11-26, board C47D0549D1C3DCA2, all via route A; original file restored and verified each time)
| Step | Variant | Result |
|---|---|---|
| 1 | s0 (safety net only) | 8/8 in band. Worker log confirms s0 was flashed and later answered the normal re-flash. |
| 1b | original | 1/1 |
| 2 | s0 + "H" recovery test | 32 hang -> watchdog -> bootloader -> re-flash cycles, all recovered; board back in ReadyState. The client's own timeout never fired (re-flash events reset it), so `pulse_run.py` now caps the recovery test at 45 s. |
| 2b | original | 2/2 |
| 3 | s1 (exact window) | 8/8 within ±0.0005 % (0-8 counts; previously 0 to -0.1 %) |
| 3b | original | 1/1 |
| 4 | s3 (window header + 10 channels) | **0/8: every result was 0 pulses** (fast runs, so the window header was applied) |
| 4b | original | 1/1, board fine |

Mistake in the original plan: s3 contains s2's 10-channel code, which had not been tested on its own.

## Isolation runs (next, each followed by an original-firmware check)
| Step | Variant | Command | Tells us |
|---|---|---|---|
| 5a | s2a = exact window + 4 channels on one PIO block (GPIO 20, 23, 25, 26) | `route_a.py run s2a -- build/fwtest/stage2_gpio20.json` | whether multi-channel counting on one PIO is OK |
| 5b | s2 = exact window + 10 channels on three PIO blocks | `route_a.py run s2 -- build/fwtest/stage2_gpio20.json` | whether using pio1/pio2 (or GPIO 22/27/28/36-38) causes the zeros |
| 5c | s1w = exact window + window header, GPIO 20 only | `route_a.py run s1w -- build/fwtest/stage3.json` | whether the header path causes the zeros |

## Isolation results (2026-11-26, board C47D0549D1C3DCA2, route A; original restored and SHA-verified each time)
| Step | Variant | Result |
|---|---|---|
| 5a | s2a (4 channels, one PIO block) | **8/8** within ±0.0005 % |
| 5a check | original | 1/1 |
| 5b | s2 (10 channels, three PIO blocks) | **0/8: every result 0 pulses** -> stopped here |
| 5b check | original | 1/1 (first attempt got no reservation, "Serials cannot be empty", because the board was still re-flashing after 5b; the retry a minute later passed) |
| 5c | s1w | (run later with the user's go-ahead) |

Conclusion: the s3 zeros come from the 10-channel code (pio1/pio2 and/or GPIOs 22/27/28/36-38), not from the
exact window or 4-channel counting on one PIO. 5c (header path) still open.

## 5c and incremental channel runs (2026-11-26, same board, route A)
| Step | Variant | Result |
|---|---|---|
| 5c | s1w (exact window + W header, GPIO 20) | **8/8** (100 ms and 10 ms windows, within ±0.021 %) |
| 5c check | original | 1/1 |
| 6a | s2b: 8 channels, pio0 + pio2 (base 16), pio1 untouched; includes GPIO 28, 36-38 | **8/8** |
| 6a check | original | 1/1 |
| 6b | s2c: 10 channels, + GPIO 22/27 on pio1 SM0-1 at base 0 | **8/8** (first attempt: reservation miss while the board settled, no firmware flashed; retry passed) |
| 6b check | original | 1/1 |
| 6c | s2x negative control: pio0 full + GPIO 22 on pio1 with pio1 base 16 | **hang -> watchdog -> bootloader -> re-flash loop** (as predicted, loader broken) |
| 6c check | original | 1/1, after cleanup (below) |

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
- Fix (s2c): pio0 (base 16) GPIO 20/23/25/26, pio2 (base 16) GPIO 28/36/37/38, pio1 (**base 0**)
  GPIO 22/27 on SM0-1, which leaves SM2-3 and program space for the loader. 10 channels, 8/8 pass.
  Rule: **never change pio1's GPIO base and never claim more than 2 of its SMs; keep pio0 likewise
  usable or leave pio1 free.**

### Incident during 6c (handled)
The run was wrapped in `timeout 600`. Its SIGTERM killed `route_a.py` without running its `finally`, so
the s2x file stayed in the worker (the hang loop never ends the reservation by itself). Recovery: `route_a.py restore`
(SHA verified). The next re-flash then installed the original firmware, which processed the 4 queued
bitstreams normally. The dead client's reservation was then ended with the client API `end` call
(own client name, this one serial). The board returned to ReadyState and the health check passed.
Fix: `route_a.py` now converts SIGTERM/SIGHUP into an exception so the restore always runs (not yet
exercised). Also: don't wrap route_a runs in `timeout`, and wait for ReadyState before each check
(otherwise "Serials cannot be empty").

## 10-pin discovery runs (2026-11-26 23:30-23:56, same board, route A, health check after every step)
Safety audit first (all passed): `discovery.bin` decoded from the exact file drives only the 10 output
cells + clock input; every RP2350 GPIO that any source maps to those pins is an input in the v2 firmware
or never configured by any firmware (iCEFARM default firmware, original pulsecount, v2); the USB-UART
bridge is not compiled in. One channel is read per run with `FEAT_REPORT_CH=k` builds (s2cr<k>, s2dr<k>),
because route A only sees `pulses:`. All channels are counted in every run; only one is reported.

Layout 1 (s2c / s2cr1-9; prediction = the old "schematic text" map):
| ch | GPIO | measured /s | = FPGA pin |
|---|---|---|---|
| 0 | 20 | 1,500,002-1,500,008 | 27 (as predicted) |
| 1 | 23 | 750,002-750,004 | 19 (as predicted) |
| 2 | 25 | 428,572-428,573 | **23** (predicted 26) |
| 3 | 26 | 500,001-500,002 | **21** (predicted 23) |
| 4 | 28 | 300,000-300,003 | **9** (predicted 18) |
| 5-7 | 36, 37, 38 | 0 | none (predicted 9, 11, 25) |
| 8 | 22 | 600,001-600,005 | 20 (as predicted) |
| 9 | 27 | 1,000,003-1,000,006 | **18** (predicted 21) |
Every reading matched the pinout diagram, so layout 2 counts GPIO 20, 22-30.

Layout 2 (s2d / s2dr1-9): **all 10 channels 20/20 within ±0.001 %**, health checks 10/10. Map in `docs/03`.

Full v2 candidates (window header + layout 2), manifest `build/fwtest/s3d_check.json` (4 W-header tests then
a header-less 1 s discovery read, ×2):
| Variant | Result |
|---|---|
| s3d | W tests 8/8; header-less read **15,000 instead of 1,500,000**: the W window was sticky (bug) |
| s3e | = s3d + one-shot window (`FEAT_WINDOW_ONESHOT=1`): **10/10** -> the v2 firmware to use |

Also during this session: two full `build.sh` runs crashed with gcc "internal compiler error:
Segmentation fault" while building host tools (pioasm, picotool) at `-j8`. Memory and disk were fine.
s3d/s3e were then built with `make -j2` of just those targets inside the existing builder image; in that
image s2d/s3d rebuild byte-identical. Worth watching (a possible host hardware/kernel issue).
Follow-up (2026-11-27, no hardware involved, nothing written to `firmware/out/`):
- s3e rebuilt 3 times from scratch in throwaway containers (86 C + 10 asm files each): all 3 byte-identical
  to the tested s3e (sha 63faf93d...).
- Stress test: the full crashing workload (orig build incl. pioasm/picotool host tools + all v2 variants,
  `make -j8`) 4 times, ~220 s each: **0 compiler errors**, all 31 firmware files byte-identical to
  `firmware/out/` every time.
- So the crash did not reproduce (2 failures, then 4 clean runs), and every tested firmware binary is
  reproducible. Cause unknown: an intermittent host fault (RAM/CPU/thermal; the PC is an i5-2400 with
  non-ECC RAM, so memory errors cannot be logged) is still possible. A memtest86+ run (needs a reboot)
  would settle it. Scripts (kept in the project, image as a parameter): `firmware/repro_variant.sh <variant> [runs]`
  (run it before flashing a new build) and `firmware/stress_build.sh [runs]`.

## Route B (2026-11-27, user's go-ahead)
Pre-checks: running worker image = `evolvablehardware/icefarm:all` (b98cc6cc, also tagged
`bmc/icefarm:backup-before-routeB`); compose config hash = running label; patch `.orig` files = running
files; control passes `kind` through (no DB constraint); overlay = 13 base layers + 4 COPY layers with
s3e (63faf93d), original pulsecount (94f27e70) and default (66d4c9cb) unchanged; offline import test
registers `pulsecount, pulsecount_v2, variance`; no reservations, all 8 available.
**Incident:** the `APPLY.md` command lacked `-p icefarm`, so Compose started a second worker
(`docker-worker-1`). In ~12 s it reflashed all 8 boards with the default firmware (all completed,
reached TestState), set them to "testing" in the DB, failed to bind 8081, and was stopped and removed
(logs in `build/routeB/`). Fixed command (with `-p icefarm`, `--no-build --pull never`, dry-run first)
recreated `icefarm-worker-1`. All 8 boards flash -> test -> available in ~11 s.
| Check | Result |
|---|---|
| original `pulsecount` health check (before and after the v2 run) | 2/2 |
| `pulsecount_v2` discovery ×2 at 1 s, ×1 at 100 ms (client header) | **3/3 evaluations, 30/30 channels**, window_us ok, pulses == ch20 |
| boards after | 8/8 available, 0 reservations, 0 errors in the worker log |
