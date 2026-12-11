# Operations guide (hardware, runs, safety)

## Safety and working rules (agreed with the user)
- Boards are used only for what the user approved (table above), reserved through the iCEFARM client API.
  **Never open `/dev/ttyACM*` directly** — the worker owns the 8 boards.
- The user is **remote**: be conservative; small steps; stop at the first unexpected result; a health
  check (`firmware/health_check_serial.sh <serial>`) after every hardware step.
- Hardware runs, firmware swaps, new firmware on boards, and **any iCEFARM container change need the
  user's go-ahead**. Offline work (building, simulating) is fine.
- iCEFARM changes: **always `docker compose -p icefarm ...`, `--no-build --pull never`, `--dry-run`
  first**, no reservations active, a rollback tag/file ready; after a restart count 8 `[ReadyState]`
  lines in `docker logs icefarm-worker-1` (the database briefly lags).
- New firmware builds: reproducibility check (`firmware/repro_variant.sh` / rebuild + compare) and the
  disassembly safety checks before a board sees them.
- FPGA designs must never drive pins the RP2350 drives: **pin 26** (tone, GPIO 24, no series resistor)
  and **pin 35** (clock, GPIO 21). Evolution changes graphs only; IO comes from the fixed template;
  the firmware interlock + client verifier enforce it.
- Show documentation links for approval before downloading anything.
- Never edit code that a live run re-imports (`tone/evolve.py`, `tone/continuous.sh` while r2c/r2n run).
- Applying an iCEFARM image restarts the worker and re-flashes **all 8 boards** — stop running experiments first.

## Cheat sheet (legacy code, until bgm replaces it)
```bash
cd ~/Desktop/bitstream-mapping-claude
S=C47D0549D1C3DCA2
firmware/health_check.sh                                            # original pulsecount, ring16 (1 eval)
ICEFARM_SERIAL=$S .venv312/bin/python tone/stage6_test.py           # detector + controls via `tone`
ICEFARM_SERIAL=$S .venv312/bin/python tone/dither_state_test.py     # locked vs dithered via `tone`
python3 tone/selftest_client.py                                     # sequences + fitness, offline
firmware/health_check_serial.sh <serial>                            # health check of any board
.venv312/bin/python tone/thompson_check.py | tone/twoin_check.py | tone/fabric_check.py   # offline checks per mode
nice python3 tone/diversity.py r2c r2n                              # diversity of the continuous runs
touch build/evolve/r2c/STOP                                         # stop a continuous run gracefully
```
Evaluating a circuit from Python: `ToneClient(...).reserveSpecific([S])`, then
`evaluate([(bin_path, sequence.header(seq, 1000, 10000, clk=1, report="high"))])` → per-segment dicts
(`tone`, `dur_us`, `high_us`, `high_ns`, `edges`, `tone_edges`, `adc1_01mv`, `adc3_01mv`); fitness with
`fitness.fitness_thompson(segments)`. The client refuses unsafe bitstreams (S4) before sending.

## Continuous runs
- Started detached: `setsid nohup tone/continuous.sh RUN SERIAL MODE &` (Thompson cell) or
  `setsid nohup tone/continuous_fabric.sh RUN SERIAL &` (digital task); 3-hour chunks, health check after each.
- Stop gracefully: `touch build/evolve/RUN/STOP` (at the next chunk end). Immediate stop: SIGTERM to the **main**
  evolve process only (not its verifier pool), then wait for the runner's exit health check.
- Monitoring: `build/evolve/RUN/run.log`, `continuous.log`, `gens.jsonl`; `python3 tone/diversity.py RUN`.

## Starting iCEFARM (reboot, crash)
`tools/icefarm_up.sh` (plan) → `tools/icefarm_up.sh --go` (starts the existing db → control → worker containers,
waits for 8 ready boards) → `--go --health` adds the board health checks. Details and the fallback when the
containers are gone: [iCEFARM startup](icefarm-startup.md).

## iCEFARM worker changes
| Image | State |
|---|---|
| `bmc/icefarm:v2-tone5-stream2-tone2` | **applied** 2026-12-05 (override `patches/icefarm_tone2/compose.override.tone2.yml`): stream2 + tone2 firmware (`tonesrc=none`, ADC1 variance) |
| `bmc/icefarm:v2-tone5-stream2` | rollback (override `patches/icefarm_stream2/compose.override.stream2.yml`) |
| `bmc/icefarm:v2-tone5-stream1` | rollback (override `patches/icefarm_pulsecount_v2/compose.override.stream.yml`) |
| `bmc/icefarm:v2-tone5` and `rollback-*` | rollback chain (`patches/icefarm_pulsecount_v2/APPLY.md`) |

Procedure: `docker compose -p icefarm …`, `--dry-run` first, no reservations, rollback file ready, 8 `[ReadyState]`
lines afterwards, health checks. **Restarting the worker re-flashes all 8 boards** — stop running experiments first.
When a new image is applied, update `ICEFARM_OVERRIDE` in `tools/icefarm_up.sh` and the table in
[iCEFARM startup](icefarm-startup.md).


## Host memory fault (2026-12-02)
Full evidence report: [history/19](../history/19_HOST_RAM_FAULT.md).
- **Symptoms:** at 01:25–01:29, 12 segfaults in unrelated programs (`journalctl -k | grep segfault`), with
  bit-flip-like fault addresses. The S4 decoder died, so the verifier refused bitstreams (fail-safe) and r2n/d8a
  stopped; r2c was stopped with its STOP file + SIGTERM. Health checks of boards A, B and D: PASS.
- **Test:** `tools/memchk.py <GB>` (numpy, fill + compare patterns): 0 errors at 1 and 2 GB; 1,163 mismatches
  at 6 GB (~19 GB resident with temporaries). Earlier isolated segfaults: Nov 13, Nov 23 (×3).
- **Consequences:** results computed under high memory load may be corrupted. Git objects pass `git fsck`.
  Board safety does not depend on host RAM: S3 (pin-26/35 OE bits, size, header) also runs in the RP2350
  firmware.
- **Before resuming runs:** boot memtest86+ (Ubuntu GRUB menu → "Memory test"), then remove or replace the
  failing DIMM; rerun `tools/memchk.py 12` (expect 0) and a health check per board; then restart the runs from their
  checkpoints (`tone/continuous*.sh`, remove `build/evolve/<run>/STOP`).
- **Until then:** keep host memory use low (no parallel heavy jobs); code and offline tests are fine.

## Die temperature is NOT recorded (2026-12-10, binding)
The RP2350 die-temperature sensor (`temp_c` in stream2, `temp0`/`temp1` in tone3) is **contaminated by FPGA activity**:
same board, same firmware, 6 reads each — constants 27.5 C, a 6 MHz counter 24–33 C, a 17 MHz oscillator 1.4–5.4 C. It is not a
temperature while a circuit runs. Rules: do **not** record it, plot it or correlate behaviour with it (the host code drops the
fields: `src/bgm/backends/icefarm.py` module docstring; the firmware sources carry the same warning). Earlier "temperature"
results (docs/history/25) are correlations with a supply-noise proxy, not thermal effects. A valid reading needs the sensor sampled
with the FPGA unconfigured/in reset (new firmware) or an external sensor.

## A board stuck in `flashing_default` (seen 2026-12-05 and 2026-12-10)
Symptom: the device table shows `flashing_default` for one board that does not come back; `lsusb` lists it as `1209:b1c0 Generic pico-ice`
(udev `ID_MODEL=pico-ice`, two CDC ports) instead of `2e8a:0009`. The worker cannot put that firmware back into the bootloader.
2026-12-10 it happened during `tools/validate_archive.py` (batch of 16 held-out evaluations, `EvaluationFailed`); cause unknown.
**Remote recovery that worked both times: `docker restart icefarm-worker-1`** (the existing container, not compose; reflashes all boards,
~20 s; then 9 `ReadyState` lines, 9 `available`, health check on every board). `usbreset` does not work without root. If it fails: unplug the
board and replug it with BOOT (SW1) held. Never run anything else against the boards while it is stuck.
