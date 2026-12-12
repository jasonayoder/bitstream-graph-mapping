# edge-counter-10ch — count rising edges on 10 FPGA pins at once (reference design)

**What it is.** RP2350 firmware that loads an FPGA bitstream and counts rising edges on 10 FPGA output pins at the
same time, in one hardware-timed window (default 1 s; a `W<us>` line before the bitstream sets 1 ms … 10 s). Result:
`pulses: N window_us: W ch: 20=N 22=N …` (GPIO numbers; GPIO 20 = FPGA pin 27).

**Why it exists.** It was built (as `pulse_count_v2`, a staged extension of iCEFARM's `pulse_count`) to measure
several outputs of the legacy research circuits at once with an exact window. bgm no longer uses it — frequencies
are measured with [timed-analog-measurement](../timed-analog-measurement/README.md) — but it is kept as a **reference
design** for future multi-output measurements (the user's decision, 2026-12-12).

**How it connects.** The iCEFARM worker flashes it for the state `edge-counter-10ch` (formerly `pulsecount_v2`). The
test `tools/firmware_trials/route_b_test.py` exercises it end to end (10 channels, two window lengths).

| GPIO (RP2350) | 20 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|
| FPGA pin | 27 | 20 | 19 | 26 | 23 | 21 | 18 | 9 | 11 | 25 |

## Files
| File | What it does |
|---|---|
| `main.cpp` | the firmware: USB protocol, window header, FPGA loading, 10-channel counting; build switches (STAGE, FEAT_*, TX_SAFE) documented at the top |
| `pulse_count.pio`, `pulse_count_gpio20.pio` | PIO edge counters (multi-channel; the original single-pin counter of stage 0) |
| `usb_descriptors.c`, `tusb_config.h` | USB device description and TinyUSB settings |
| `led_helpers.cpp`, `leds_helpers.hpp` | the board's RGB status LED |
| `CMakeLists.txt`, `pico_sdk_import.cmake` | build definition: the one deployed variant |
| `build.sh` | builds it in the builder container → `firmware/out/edge-counter-10ch/edge_counter_10ch.uf2` |
| `CHANGELOG.md` | the development variants s0 … s3f |

**How it is built and deployed** (inputs, variants, which binary goes into the worker image): see
[How each family is built](../README.md#how-each-family-is-built) in `firmware/README.md`.
