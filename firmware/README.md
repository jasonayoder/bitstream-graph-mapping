# Firmware

**Deployed (2026-12-12, worker image `…-tone4-txsafe`):** `tone` state = **tone4** (`tone4_fw/`, build `tone4_t1d`),
`stream` state = **stream3** (`stream3_fw/`, build `stream3_t1`), `pulsecount_v2` state = **pulse_count_v2 s3f**
(`pulse_count_v2/`, `TX_SAFE=1`). All three carry the USB output fix of journals 28/29 (`TX_SAFE`: every line its own
USB burst, no burst ends on a full 64-byte packet — a burst that did needed a zero-length packet that never reached
the host, and the worker then waited forever for the ready line). Builds: `build_tone4.sh`, `build_stream3.sh`,
`build_pulse_count_v2.sh <outdir> s3f` (throwaway containers; never rebuild the builder image for this).
Older generations (tone_fw … tone3_fw, stream_fw, stream2_fw) are kept for reference; item 2 of `WORKLOG.md` reviews
names and which ones are still needed.

## Original notes (Option C draft, 2026-11)

`build.sh` builds in a private Docker image (`bmc-pico-fw-builder`) that reproduces iCEFARM's
firmware-builder stage: ubuntu:noble-20251013, gcc-arm-none-eabi, pico-ice-sdk @ e5f71da.
It does not touch the running iCEFARM containers.

- `pulse_count_orig/`: unmodified copy of iCEFARM's pulse_count. Its build in `out/bitstream_over_usb.uf2`
  is byte-identical to the deployed `out/deployed_pulse_count.uf2` except for the embedded build date
  (2 bytes), so the toolchain is confirmed to match.
- `pulse_count_v2/`: Option C.
  - The window is started on all channels in one cycle (PIO multi-mask enable) and stopped by a hardware
    alarm. The measured window is reported as `window_us`, so pulses/s = pulses / window_us.
  - An optional `W<us>\n` line before a bitstream sets the window (1 ms - 10 s; default 1 s).
  - It counts 10 GPIOs at once. **Use layout 2** (`FEAT_LAYOUT=2`, variants s2d/s2dr<k>/s3d): GPIO 20, 22-30,
    = the RP2350 side of the 10 shared FPGA pins, measured on hardware (map in `docs/03`). The original
    layout (s2/s3: GPIO 20, 22, 23, 25-28, 36-38) was **wrong twice**: 36-38 are not wired to the FPGA,
    and it claimed every SM on pio0 and pio1, which starves pico-ice-sdk's PIO-based FPGA loader
    (every reading 0). GPIO 21 (the FPGA clock) and the FPGA SPI/reset/done pins are never touched.
  - `FEAT_REPORT_CH=k` reports channel k as `pulses:` so route A (which only sees that number) can read
    any one channel.
  - The result line `pulses: N window_us: W ch: 20=N 22=N ...` keeps "pulses:" first, so iCEFARM's
    existing pulsecount parser still works unchanged.

Deploying needs a decision about the shared iCEFARM worker. Either add a new state (e.g.
`pulsecount_v2`) that flashes `pulse_count_v2.uf2` and parses `window_us` and `ch:`, or replace the
pulsecount firmware file, which affects every user of that state.

## Tone-discrimination firmware (`tone_fw/`, 2026-11-27/28)
Thompson-style tone task (docs/09, docs/12): T header (tones, clock on/off/÷n, segment list, `tonesrc=pwm|gpout`),
interlock (refuses bitstreams driving FPGA pins 26/35), own CDONE check via ADC, PWM or dithered GPOUT2 tone on
GPIO 24, per-segment high time / edges / ADC1+ADC3 means. Build: `firmware/build_tone.sh` → `out/tone_t0|t0d|t1|t1d`
(t0 = disarmed: never drives GPIO 24; d = diagnostic error codes). Deployed in the worker as `tone.uf2` (tone_t1d).
Host test of the parser/interlock: `gcc -Itone_fw tone_fw/host_test.c`.
