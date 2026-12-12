# upstream-pulse-count — iCEFARM's own pulse-count firmware (unmodified reference copy)

**What it is.** An unmodified copy of iCEFARM's `firmware/pulse_count` (github.com/evolvablehardware/iCEFARM): it
loads a bitstream and counts rising edges on FPGA pin 27 for about one second, printing `…, pulses: N`. iCEFARM's
worker flashes its own copy of it for the `pulsecount` state — which is what the board health check uses
(`tools/hardware_checks/health_check.py`).

**Why it is kept here.** (1) To prove that our build container reproduces iCEFARM's firmware build (the two binaries
were byte-identical except the 2-byte build date, 2026-11-25), so firmware we build runs on the same toolchain;
(2) as the starting point all bgm firmwares were derived from, and a reference for future designs. Do not modify it:
changes belong in our own firmwares.

| File | What it does |
|---|---|
| `main.cpp` | iCEFARM's firmware: USB protocol, bitstream reception, FPGA loading, 1 s edge count on pin 27 |
| `pulse_count.pio` | the PIO edge counter |
| `usb_descriptors.c`, `tusb_config.h`, `led_helpers.cpp`, `leds_helpers.hpp` | USB description, TinyUSB settings, status LED |
| `CMakeLists.txt`, `pico_sdk_import.cmake` | upstream build definition (target `bitstream_over_usb`) |
| `build.sh` | builds it in the builder container → `firmware/out/upstream-pulse-count/bitstream_over_usb.uf2` |

**How it is built and deployed** (inputs, variants, which binary goes into the worker image): see
[How each family is built](../README.md#how-each-family-is-built) in `firmware/README.md`.
