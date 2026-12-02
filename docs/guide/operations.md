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

## iCEFARM worker changes
See `patches/icefarm_pulsecount_v2/APPLY.md`: `docker compose -p icefarm …`, `--dry-run` first, no reservations,
rollback file ready, 8 `[ReadyState]` lines afterwards, health checks. **Restarting the worker re-flashes all 8
boards** — stop running experiments first.
