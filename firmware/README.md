# firmware — the programs on the boards' RP2350 microcontroller

**What lives here.** Each pico2-ice board has two chips: the **iCE40 FPGA**, where evolved circuits run, and the
**RP2350 microcontroller**, which receives a circuit (a 104,090-byte bitstream) over USB, loads it into the FPGA,
drives the FPGA's input and clock pins, measures its output pins and reports one result line. The **firmware** is the
RP2350's program. Different experiments need different measurements, so there are four firmware families, one folder
each, each with a README (what it does and why), a CHANGELOG (its versions) and a `build.sh`.

**How a firmware gets onto a board.** The iCEFARM worker (our local board server, `lab/yatima/`) flashes the firmware
that belongs to the **state** a client reserves the board in. The worker image (`lab/yatima/icefarm/`) contains the
built `.uf2` files; bgm's backends reserve boards in the matching state.

| Folder | What it does | Used for | Status |
|---|---|---|---|
| [`timed-analog-measurement/`](timed-analog-measurement/README.md) | runs timed segments, optionally with a tone into FPGA pin 26, and measures pin 27: high time, rising edges, ADC voltage | analog tone task, pulse-count / oscillation (frequency), variance maximisation | **deployed** (v4; formerly tone4) |
| [`clocked-digital-stream/`](clocked-digital-stream/README.md) | steps the FPGA clock one cycle at a time, one input bit per cycle, samples the output(s) after each cycle | all digital tasks; bit-for-bit comparison with the simulator | **deployed** (v3; formerly stream3) |
| [`edge-counter-10ch/`](edge-counter-10ch/README.md) | counts rising edges on 10 FPGA pins at once in one timed window | legacy research runs; reference for multi-output designs | deployed, not used by bgm (formerly pulse_count_v2) |
| [`upstream-pulse-count/`](upstream-pulse-count/README.md) | iCEFARM's own firmware, unmodified: 1 s edge count on pin 27 | the board health check (iCEFARM's `pulsecount` state); toolchain reference | reference copy |

All our firmwares share the same safety rules (docs/guide/operations.md): before loading, the firmware checks that
the bitstream does not drive FPGA pins 26 and 35 (which the RP2350 drives) — the firmware interlock — and bgm checks
the same on the PC before sending (the client verifier); a watchdog reboots a hung board into its USB bootloader so the
worker can re-flash it remotely. Since 2026-12-12 every line they send goes out as its own USB burst that never ends on
a full 64-byte packet (the fix for the board hang of journals 28/29).

## Files
| File | What it does |
|---|---|
| `Dockerfile`, `build.sh` | the builder image `bmc-pico-fw-builder`: the compiler and pico-ice-sdk commit iCEFARM uses; `build.sh` builds the image (rarely needed) |
| `repro_check.sh` | reproducibility check: builds a family twice from scratch and compares byte for byte (required before a board sees a new build) |
| `<family>/build.sh` | builds that firmware's variants in a throwaway container → `out/<family>/` (`out/` is not in git) |
| `REVIEW_2026-12-12.md` | the review and naming decision that produced this layout (WORKLOG item 2) |

**Build and check a firmware:**
```bash
firmware/timed-analog-measurement/build.sh                 # -> firmware/out/timed-analog-measurement/*.uf2 (+ sha256)
firmware/repro_check.sh timed-analog-measurement           # two clean builds identical?
gcc -Ifirmware/timed-analog-measurement firmware/timed-analog-measurement/host_test.c -o /tmp/host_test   # parser test
```
Deploying a new build means a new worker image overlay (`lab/yatima/icefarm/`) and needs the user's go-ahead.

**Retired (2026-12-12):** the older generations `tone_fw`, `tone2_fw`, `tone3_fw`, `stream_fw`, `stream2_fw` and the
pulse_count_v2 development variants s0 … s3e — their source is in git history, their binaries in the rollback worker
images; each family's CHANGELOG says what every version added. Firmware test scripts from the early trials are in
[`tools/firmware_trials/`](../tools/firmware_trials/README.md); the board health check in
[`tools/hardware_checks/`](../tools/hardware_checks/README.md).
