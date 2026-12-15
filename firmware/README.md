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
| [`timed-analog-measurement/`](timed-analog-measurement/README.md) | runs timed segments, optionally with a tone into FPGA pin 26, and measures pin 27: high time, rising edges, ADC voltage | analog tone task, pulse-count / oscillation (frequency), variance maximisation | **deployed** (v4; formerly tone4); v5 (patch uploads) in the state `timed-analog-measurement-patch` |
| [`clocked-digital-stream/`](clocked-digital-stream/README.md) | steps the FPGA clock one cycle at a time, one input bit per cycle, samples the output(s) after each cycle | all digital tasks; bit-for-bit comparison with the simulator | **deployed** (v4 since 2026-12-15: patch uploads; formerly stream3) |
| [`edge-counter-10ch/`](edge-counter-10ch/README.md) | counts rising edges on 10 FPGA pins at once in one timed window | legacy research runs; reference for multi-output designs | deployed, not used by bgm (formerly pulse_count_v2) |
| [`upstream-pulse-count/`](upstream-pulse-count/README.md) | iCEFARM's own firmware, unmodified: 1 s edge count on pin 27 | the board health check (iCEFARM's `pulsecount` state); toolchain reference | reference copy |

**Safety (docs/guide/operations.md).** No FPGA design may drive FPGA pins 26 and 35, because the RP2350 drives
them. bgm checks every bitstream for this on the PC before sending it (the client verifier); `timed-analog-measurement`
and `clocked-digital-stream` check it again on the board before loading (the firmware interlock, `interlock.h`). Our
three firmwares (all except `upstream-pulse-count`) have a watchdog that reboots a hung board into its USB bootloader,
so the worker can re-flash it remotely, and since 2026-12-12 send every line as its own USB burst that never ends on a
full 64-byte packet (the fix for the board hang, journals 28/29: `TX_SAFE`).

## How the pieces fit together: from source code to a board
A firmware goes through five steps before an experiment uses it:

1. **The builder image** (`Dockerfile`, built once by `build.sh` as `bmc-pico-fw-builder`). It holds the ARM compiler
   and the pico-ice-sdk (which contains the Raspberry Pi pico-sdk and TinyUSB) at exactly the commit iCEFARM uses, so
   our binaries are made with the same tools as iCEFARM's own firmware. We proved this once: building
   `upstream-pulse-count` in this image gives iCEFARM's deployed binary byte for byte (apart from a 2-byte build date).
2. **The family build** (`<family>/build.sh`). It starts a throwaway container from the builder image, copies the
   family's folder into it, runs `cmake -DPICO_BOARD=pico2_ice` and `make`, and copies the results to
   `out/<family>/` (`.uf2` = the file a board is flashed with, `.elf` = the same program with symbols, for inspection).
   `CMakeLists.txt` decides which **variants** are built: the same source compiled with different switches. The
   `.pio` files are small programs for the RP2350's PIO blocks (hardware state machines that count edges or step the
   clock with exact timing); the build turns each into a C header.
3. **The checks** before a new build may touch a board: `repro_check.sh <family>` (two clean builds must be identical,
   so the binary depends only on the source) and, for the two families with a parser, `host_test.c` (the parser and
   the interlock compiled on the PC and fed test lines and bitstreams).
4. **The worker image.** The deployed variant's `.uf2` is copied, under the family name, into a small overlay image
   on top of the previous worker image (`lab/yatima/icefarm/<overlay>/Dockerfile.*`, today `icefarm_names/` →
   `bmc/icefarm:bgm-names-1`). A config setting tells the worker which file belongs to which state (e.g.
   `ICEFARM_TIMED_ANALOG_MEASUREMENT` → `firmware/timed-analog-measurement/timed-analog-measurement.uf2`). Applying a
   new image needs the user's go-ahead (it re-flashes every board).
5. **Use.** A bgm backend reserves a board **in a state**; the worker flashes that state's firmware onto the board's
   RP2350 and then forwards each evaluation (header line + bitstream) over USB serial and the result line back.

```mermaid
flowchart LR
    D[Dockerfile<br/>compiler + pico-ice-sdk] -->|build.sh| B[builder image<br/>bmc-pico-fw-builder]
    S[family folder<br/>main.cpp, *.pio,<br/>CMakeLists.txt] --> FB
    B --> FB["each family: build.sh<br/>in a throwaway container"]
    FB --> O["out/family-name/*.uf2<br/>(all variants)"]
    O --> K[repro_check.sh<br/>+ host_test.c]
    K -->|deployed variant| I[worker image overlay<br/>lab/yatima/icefarm/]
    I --> W[iCEFARM worker<br/>state = family name]
    W -->|flashes on reservation| R[board RP2350]
    C[bgm backend] -->|reserve state,<br/>send evaluations| W
```

### How each family is built
The families differ in their extra inputs, their variants and in which binary is actually deployed.

| | `timed-analog-measurement` | `clocked-digital-stream` | `edge-counter-10ch` | `upstream-pulse-count` |
|---|---|---|---|---|
| **Generated before the build** | `interlock.h`, written by `gen_interlock_h.py` from `src/bgm/data/interlock.json` (the protected pins' bits; `build.sh` runs it) | same as left | — (no on-board interlock; relies on bgm's client verifier) | — |
| **PIO programs** | `tone.pio` (edge counter; the tone itself comes from a PWM timer) | `stream.pio` (one loop = one FPGA clock cycle: set the input bit, clock high, sample the outputs) | `pulse_count.pio` (one counter per channel) and `pulse_count_gpio20.pio` (iCEFARM's original) | `pulse_count.pio` |
| **Variants** (`CMakeLists.txt`) | `t0`, `t1` (tone output disarmed / armed), `t0d`, `t1d` (+ diagnostic codes) | `t0`, `t1` (disarmed / armed), `t0d`, `t1d` (+ diagnostic codes) | one, with fixed switches `STAGE=3 FEAT_LAYOUT=2 FEAT_CHANNELS=10 FEAT_WINDOW_ONESHOT=1 TX_SAFE=1` | one (`bitstream_over_usb`), upstream source unchanged |
| **Deployed binary** | `timed_analog_measurement_t1d.uf2` (v4; v5 `t1d`/`t0d` for the patch states) | `clocked_digital_stream_t1.uf2` (v4; disarmed `t0` for the state `clocked-digital-stream-t0`) | `edge_counter_10ch.uf2` | iCEFARM's own build in the base image `evolvablehardware/icefarm:all` (ours is a reference copy) |
| **In the worker image as** | `firmware/timed-analog-measurement/timed-analog-measurement.uf2` (v5: `…-v5.uf2`, `…-v5-t0.uf2`) | `firmware/clocked-digital-stream/clocked-digital-stream-v4.uf2` (v3 kept as `clocked-digital-stream.uf2`) | `firmware/edge-counter-10ch/edge-counter-10ch.uf2` | iCEFARM's `pulsecount` firmware (unchanged) |
| **Checks before deploying** | `repro_check.sh` + `host_test.c` (tone header parser, interlock) | `repro_check.sh` + `host_test.c` (stream line parser, interlock) | `repro_check.sh` | none needed (not deployed by us); also built inside the builder image as the toolchain proof |
| **Used by** | bgm backend `timed-analog-measurement` (tasks `tone-analog`, `pulsecount`, `oscillation`, `varmax`) | bgm backend `clocked-digital-stream` (all digital tasks) | `tools/firmware_trials/route_b_test.py` (no bgm backend) | the board health check (`tools/hardware_checks/health_check.py`) |

The "disarmed" variants (`t0`, `t0d`) never drive the input into the FPGA (the stream variant never runs the stream);
they exist to test the interlock and the protocol on hardware with no risk to the board. The `d` variants report
*why* an evaluation stopped early (e.g. `91000000 + k`: interlock rejected; `9300vvvv`: FPGA not configured) instead
of a plain "0"; the deployed timed-analog-measurement firmware is `t1d` so that such failures are visible in results.

## Files
| File | What it does |
|---|---|
| `common/` | code shared by several families (patch uploads: `patch.h`, `gen_patch_files.py`) — [README](common/README.md) |
| `Dockerfile`, `build.sh` | the builder image `bmc-pico-fw-builder`: the compiler and pico-ice-sdk commit iCEFARM uses; `build.sh` builds the image (rarely needed) |
| `repro_check.sh` | reproducibility check: builds a family twice from scratch and compares byte for byte (required before a board sees a new build) |
| `<family>/build.sh` | builds that firmware's variants in a throwaway container → `out/<family>/` (`out/` is not in git; see [How each family is built](#how-each-family-is-built)) |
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
