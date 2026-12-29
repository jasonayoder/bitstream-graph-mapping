# Operations guide (hardware safety and working rules)

Lab-independent rules for running `bgm` on pico2-ice boards through iCEFARM. Everything specific to the local machine —
host, board serials, worker images, start-up after a reboot, recovery of stuck boards — is in
[`lab/yatima/README.md`](../../lab/yatima/README.md).

## Safety rules (binding)
- **FPGA designs must never drive the pins the RP2350 drives:** **pin 26** (tone/input, GPIO 24, no series resistor) and
  **pin 35** (clock, GPIO 21). Evolution changes graphs only; IO comes from the fixed template. Two independent checks
  enforce it: the client verifier **S4** (`bgm.chip.interlock.verify_file`, full decode of every bitstream before it is
  sent; any refusal stops the run) and the firmware interlock **S3** on the RP2350 (size, header, output-enable bits).
  Since 2026-12-14 a validated **safety mask** lets S4 be skipped for bitstreams that provably keep the verified pin
  configuration (S3 still runs on every bitstream; samples and anything unexpected still get S4): the binding rules
  for that, and for keeping new templates and firmware safe, are in [safety checks](safety-checks.md).
- **The eight safety rules by name** (from the tone-task safety design, [journal 09](../history/09_TONE_DISCRIMINATION_PLAN.md);
  code and older notes cite them by their short codes S1–S8):

  | Code | Name | What it means |
  |---|---|---|
  | S1 | **drive only after a verified load** | the firmware drives the FPGA's input pin (GPIO 24 → pin 26) only after the bitstream passed the interlock, loaded, and the FPGA reports "configured"; it releases the pin before reporting and on every error |
  | S2 | **weakest drive** | GPIO 24 at 2 mA drive strength and slow slew, so a conflict would be as gentle as possible |
  | S3 | **firmware interlock** | before loading, the firmware checks size, header and the output-enable bits of pins 26 and 35, and refuses an unsafe bitstream |
  | S4 | **client verifier** | before sending, bgm decodes every bitstream completely and refuses any design with an unexpected output (`bgm.chip.interlock.verify_file`) |
  | S5 | **the compiler owns the IO** | evolution changes only the logic; all IO cells come from the fixed template (input 26, output 27, clock 35) |
  | S6 | **the usual hardware rules** | boards only via iCEFARM, a watchdog that reboots a hung board, a health check after every step, a go-ahead before hardware steps |
  | S7 | **care with clockless loops** | combinational loops can oscillate very fast; watch long clockless runs (the die-temperature part of this rule is void, see below) |
  | S8 | **disarmed builds for failure tests** | tests that deliberately send a bad bitstream use a firmware build with the input drive compiled out (`t0` variants) |

- **Boards are used only through iCEFARM reservations.** Never open `/dev/ttyACM*` directly: the worker owns the boards.
- **A health check after every hardware step** (`tools/hardware_checks/health_check_serial.sh <serial>` → `1/1 evaluations passed`);
  `bgm` runs one at the end of every run and after any anomaly. Stop at the first unexpected result.
- **Ask first:** hardware runs, new firmware, worker image changes and anything that re-flashes boards need the user's
  go-ahead. Offline work (building, simulating, analysis) does not.
- **New firmware builds:** reproducibility check (rebuild + compare, `firmware/repro_check.sh`) and the host tests
  (`tests/slow`) before a board sees them.
- **iCEFARM changes:** `docker compose -p icefarm …` with the applied override, `--no-build --pull never`, `--dry-run`
  first, no reservations active, a rollback ready (procedure: [`lab/yatima/icefarm/`](../../lab/yatima/icefarm/README.md)).
- **Host checks:** `tools/host/hw_guard.sh` (no new kernel segfaults, enough free memory) before long hardware stages.
- Show documentation links for approval before downloading anything.

## Die temperature is NOT recorded (2026-12-10, binding)
The RP2350 die-temperature sensor (`temp_c` in stream2, `temp0`/`temp1` in tone3) is **contaminated by FPGA activity**:
same board, same firmware, 6 reads each — constants 27.5 C, a 6 MHz counter 24–33 C, a 17 MHz oscillator 1.4–5.4 C. It is
not a temperature while a circuit runs. Rules: do **not** record it, plot it or correlate behaviour with it (the host code
drops the fields: `src/bgm/backends/icefarm.py` module docstring; the firmware sources carry the same warning). Earlier
"temperature" results ([journal 25 — VarMax replicate and interleaved ablation](../history/25_REP2_VARMAX_TEMP_ABLATION.md)) are correlations with a supply-noise
proxy, not thermal effects. A valid reading needs the sensor sampled with the FPGA unconfigured/in reset (new firmware)
or an external sensor.

**One exception (user, 2026-12-29: approved as worded in `pulse_decay/PLAN_TEMPERATURE.md`; it takes effect only if
that plan's validation, "stage 0", passes — result in WORKLOG item 24):** the *quiet read* of the pulse-ring design.
`pulse_decay/trial2.py` sends a stream that ends with the design cleared and everything switched off (no pulse, no
oscillating mode, aggressors off; checked in simulation: nothing toggles); the stream's end stops the stepped clock,
and the firmware then samples the sensor. Only these readings are recorded, as `quiet_temp_c`. Readings taken in any
other state are logged as `contaminated_temp_c` solely to validate the quiet read, and are never interpreted as
temperatures. Everything else (evolved circuits, every other tool, the general backend) is unchanged: not recorded.
The value is the RP2350's own temperature, uncalibrated in absolute terms: use changes, not absolute values.

## Running on hardware with bgm
- Configs name boards by letter (`boards: {serials: [I]}`); the letters resolve through the lab's `boards.yaml`.
- Start a run in the background and keep its log: `nohup bgm run <config> > run.log 2>&1 &`. The run
  directory (`runs/<date>_<name>/`) holds every evaluation, checkpoints and the health checks; `bgm resume <run dir>`
  continues after an interruption.
- Long analyses (ablation, interleaved replication, archive validation) write their measurements incrementally and
  resume when rerun (`tools/README.md`).
- USB identities: an idle board is `2e8a:0009` "Pico"; a board in use by the `tone`/`stream` firmware is `1209:b1c0`
  "pico-ice" (normal). A board that stays `flashing_default` after its reservation: [lab recovery](../../lab/yatima/README.md#recovery).

## Legacy runs (retired)
The legacy research code and its continuous runs (r2c, r2n, d8a) were retired on 2026-12-11: [`legacy/README.md`](https://github.com/jasonayoder/bitstream-graph-mapping/tree/legacy-final/legacy/README.md) (archived, tag `legacy-final`).
The host memory fault of 2026-12-02 that stopped them is documented in [journal 19 — host memory fault](../history/19_HOST_RAM_FAULT.md) and
summarised in the [lab README](../../lab/yatima/README.md#host).
