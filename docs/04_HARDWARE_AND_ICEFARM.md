# Hardware and iCEFARM: setup, firmware contract, how to run tests

## Hardware
- **8 × pico2-ice** (tinyVision.ai; **RP2350B** MCU + **iCE40UP5K-SG48** FPGA), on Realtek USB hubs,
  attached to an Ubuntu 22.04 x86_64 host. They are NOT pico-ice/RP2040.
- Serials: 0DD72323B12CBB01, 776AD2A4E188A95A, C47D0549D1C3DCA2, BD034A15C6F8EA5C, EFB54F1CAC02552B,
  B6E59229BFBEB098, 800CE6BD9F87C6F5, 34F650D6EEA51406. All enumerate as `2e8a:0009` "Pico" with CDC
  serial + "Reset" interface.
- Board used for the firmware trial: **C47D0549D1C3DCA2**. Earlier runs also used 0DD72323B12CBB01.
- The user is in the `dialout` group, but **don't open the serial ports**: iCEFARM owns them.
- Python 3.12 is at `/usr/bin/python3.12`. The project venv `.venv312` has `icefarm==0.1.16`.

## iCEFARM (evolvablehardware/iCEFARM)
- Runs in Docker: `icefarm-worker-1` (port 8081), `icefarm-control-1` (8080, debug panel at
  http://localhost:8080), `icefarm-db-1` (postgres 5433). Image `evolvablehardware/icefarm:all`,
  **version 0.1.16**, up since 2026-11-13. **Since 2026-11-28 22:11 the worker runs the overlay
  `bmc/icefarm:v2-tone5`** (pulsecount_v2 + tone with the dithered option; history in APPLY.md) (control and db unchanged); rollback in `patches/icefarm_pulsecount_v2/APPLY.md`.
- Compose project name is **`icefarm`**: always pass `-p icefarm` (and dry-run first). Without it Compose
  starts a second worker that grabs all 8 boards (happened once, 2026-11-27).
- **Started from `~/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml`**. `~/Desktop/iCEFARM` is
  a different, older checkout (0.1.15).
- Worker "states" = firmware options: `pulsecount`, `variance`, and (overlay) `pulsecount_v2`, `tone`
  (client `tone/tone_client.py`, test `tone/stage5b_test.py`, result format in `patches/icefarm_pulsecount_v2/ToneState.py`). Each state flashes its firmware (1200-baud
  bootloader signal → UF2 drive → copy), then an `UploadState` sends bitstream files over serial and parses
  a result line. After a reservation the worker flashes `default` firmware again. Reservations expire after
  1 h idle. End them with Ctrl-C (SIGINT), not SIGTERM.
- Firmware paths (env in the container): `ICEFARM_PULSE_COUNT=src/icefarm/worker/firmware/pulse_count/build/bitstream_over_usb.uf2`
  (under `/usr/local/app`), plus `ICEFARM_DEFAULT` and `ICEFARM_VARIANCE`.
- Worker log: `docker exec icefarm-worker-1 sh -c 'grep <SERIAL> /usr/local/app/worker_logs | tail'`.
  It shows FlashState, ReadyState, results.
- Client API (0.1.16): `from icefarm.client.lib.pulsecount import PulseCountBaseClient`;
  `client = PulseCountBaseClient(url, name, logger)` (connects immediately); `reserve(1)` or
  `reserveSpecific([serial])`; `evaluateBitstreams([paths])` yields `Result(serial, evaluation, value)`.

## `pulsecount_v2` (route B, applied 2026-11-27)
- Firmware s3e: hardware-timed window (±0.001 %), optional `W<us>` header for one bitstream (1 ms-10 s,
  default 1 s), counts GPIO 20, 22-30 = the 10 shared FPGA pins (map in `docs/03`), watchdog -> USB
  bootloader safety net.
- Client: `firmware/icefarm_v2_client.py` -> `PulseCountV2Client(url, name, logger)`; `reserveSpecific([serial])`;
  `evaluateBitstreams(paths, window_us=None)` -> `Result.value = {"pulses": N, "window_us": W, "ch": {"20": N, ...}}`
  (`pulses` = GPIO 20 = FPGA pin 27, `ch` keys are RP2350 GPIO numbers).
- Test: `ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python firmware/route_b_test.py` (discovery design,
  checks all 10 channels and window_us; 30/30 on 2026-11-27).

## `variance` (VarMax) state — does NOT see the FPGA on an unmodified pico2-ice (found 2026-11-27)
- Firmware (`iCEFARM/firmware/variance/main.cpp`): after loading, 500 ADC reads every 100 us (~50 ms) ->
  `samples: ...`; worker fitness = sum |s[i+1]-s[i]| / N (rewards a constantly changing output).
- Written for pico-ice (RP2040: ADC1 = GPIO 27): `adc_gpio_init(27)`, `adc_select_input(1)`. Built for
  `pico2_ice` (RP2350B, ADC_BASE_PIN 40): parameter checks are compiled out, so GPIO 27 (wired to FPGA
  pin 18) is just made a hi-Z analog pad, and ADC input 1 = **GPIO 41 = J3 pin 19, an unconnected pad**.
  The fitness is noise of a floating (pulled-down) pin, independent of the circuit. FPGA pin 27 is on
  GPIO 20, which has no ADC.
- A wire J3-9 (ICE_27) -> J3-19 (ADC1) makes it read pin 27 as intended (raw; an RC filter there would
  suppress the sample-to-sample changes VarMax rewards). See docs/09 section 11.
- **Confirmed on hardware 2026-11-27** (board C47D0549D1C3DCA2, `firmware/varmax_test.py`, raw samples
  requested): pin 27 constant low, constant high and toggling at 1.5 MHz (ring16) all gave mean ADC
  reading 54 counts (~44 mV), range 50-82, fitness 0.56-0.71. The fitness does not depend on the circuit.

## `tone` and `stream` states (2026-11-27 / 2026-12-01)
- `tone` (deployed, image v2-tone5): tone sequences on pin 26, clock on/off/÷n, per-segment high time/edges
  (+ ADC); client `tone/tone_client.py`; docs/09, docs/12.
- `stream` (**built, not yet applied**, image v2-tone5-stream1): stepped clock on pin 35 driven by PIO, one
  input bit per cycle on pin 26, pin 27 sampled after each edge, zero start (clock stopped before the load);
  header `S hz= n= bits=`; client `tone/stream_client.py`; firmware `firmware/stream_fw`; docs/17.
- Reservations last **1 hour**: long clients call `client.extend([serial])` (sets end = now + 1 h); a stale
  reservation is ended with `BaseAPI(url, <same client name>, logger).end([serial])` (docs/14).
- Health check for any board: `firmware/health_check_serial.sh <serial>`.

## Pulse-count firmware contract (deployed; source = iCEFARM `firmware/pulse_count/main.cpp`)
- Receives **exactly 104,090 bytes** over USB CDC (the worker sends the file unchanged; no padding,
  no checks). A short file stalls until the 2 s receive timeout; a long one bleeds into the next.
- Writes all bytes to FPGA CRAM (leading `ff 00 00 ff` is ignored by the FPGA).
- FPGA clock = RP2350 clk_usb / 1 = **exactly 48 MHz** on FPGA pin 35 (GPIO 21).
- Counts rising edges on **GPIO 20 = FPGA pin 27** with PIO (`wait 0/wait 1/jmp x--`), window
  `to_ms_since_boot()+1000` → **999–1000 ms**, so correct circuits read **0 to −0.1 %** low.
- Prints `... pulses: N`; the worker parser takes the regex `pulses: ([0-9]+)` only.
- Counts correctly at least up to 24 MHz output rate (tested).

## Running hardware tests
```bash
cd ~/Desktop/bitstream-mapping-claude
.venv312/bin/python pulse_run.py                                   # build/pulse/manifest.json
.venv312/bin/python pulse_run.py build/batch2/manifest.json        # any manifest
ICEFARM_SERIAL=C47D0549D1C3DCA2 REPEATS=1 .venv312/bin/python pulse_run.py build/fwtest/recovered.json
```
- `pulse_run.py`: wrap in `timeout -s INT <seconds>` if you need a cap (SIGINT ends the reservation
  cleanly). Never wrap `firmware/route_a.py` in `timeout` (see FIRMWARE_TEST_PLAN, 6c).
- Manifest entry fields: `name, bin, predicted_pulses_per_s, pass` (offline verified), optional
  `slack_counts` (default 3; batch 2 uses 3 + edges per output period), `band` [lo, hi] (default
  [−0.001, 0]), `window_s`, `expect_failure`.
- Results are appended to `build/pulse/hardware_results.jsonl`.
- Pass rule (Option A): pred·(1+lo) − slack ≤ measured ≤ pred·(1+hi) + slack.
- The recovery test is capped at 45 s (`RECOVERY_SECONDS`); iCEFARM's re-flash events stop the client
  timeout from firing.

## Building bitstreams for hardware
Every file needs: the template IO (clock 35, output pin), `icebox_colbuf -f`, an inserted `.comment`
line, then icepack → 104,090 bytes. Offline checks before any hardware run: size and header vs the
iCEFARM reference, decompile = compile, contention 0 (identical-bit aliases deduped), no stray spans,
node-level sim match, pin-level sim rate = prediction.
