# bgm-v4-1 worker image — patch uploads in production (WORKLOG item 15)

`bmc/icefarm:bgm-v4-1` = `bmc/icefarm:bgm-names-1` + patch uploads (the user's decision, 2026-12-15: "switch production
to v4 for the digital and add a patch option for the analog too"). It replaces the trial image `bgm-patch-1`
(`../icefarm_patch/`), whose states `clocked-digital-stream-patch(-t0)` no longer exist.

| State | Firmware | File in the image | Setting |
|---|---|---|---|
| `clocked-digital-stream` | clocked-digital-stream **v4** (`t1`), was v3 | `firmware/clocked-digital-stream/clocked-digital-stream-v4.uf2` | `ICEFARM_CLOCKED_DIGITAL_STREAM` (points to the v4 file; v3 stays as `clocked-digital-stream.uf2`) |
| `clocked-digital-stream-t0` | v4, **disarmed** (`t0`), for the interlock test S8 | `…/clocked-digital-stream-v4-t0.uf2` | `ICEFARM_CLOCKED_DIGITAL_STREAM_T0` |
| `timed-analog-measurement` | v4 (`t1d`), **unchanged** | `firmware/timed-analog-measurement/timed-analog-measurement.uf2` | `ICEFARM_TIMED_ANALOG_MEASUREMENT` |
| `timed-analog-measurement-patch` | **v5** (`t1d`): v4 + patch uploads | `…/timed-analog-measurement-v5.uf2` | `ICEFARM_TIMED_ANALOG_MEASUREMENT_PATCH` |
| `timed-analog-measurement-patch-t0` | v5, **disarmed** (`t0d`), for S8 | `…/timed-analog-measurement-v5-t0.uf2` | `ICEFARM_TIMED_ANALOG_MEASUREMENT_PATCH_T0` |

`edge-counter-10ch`, `pulsecount` (health check) and `variance` are unchanged. bgm: digital runs use patch uploads by
default (`backend.params.upload: full` to switch them off); analog runs with `upload: patch` reserve the v5 state.
Both firmwares print `fw=4` / `fw=5` on their result lines; bgm falls back to full uploads for a board without it
(e.g. after a rollback).

Files: `PatchStates.py` (the three new states; they reuse the existing result-line parsers), `reservable__init__.py`,
`Config.py` (the new settings), the four `.uf2` files, `Dockerfile.v4`, `compose.override.v4.yml`.

Checks before applying (2026-12-15): `firmware/repro_check.sh` for both families → REPRODUCIBLE; host and backend tests
(`tests/slow/test_firmware_patch.py`, `test_backends_fake.py`, `test_stream2_probe.py`) pass; the state list of the
image; the production v4 is the same code as the v4 that passed S8 and the timing on 2026-12-14, plus `fw=4` on its
result line.

Apply: no reservations active, dry run, then
`docker compose -p icefarm -f <compose.yml> -f compose.override.v4.yml up -d --no-deps --no-build --pull never worker`;
9 ReadyState, 9 available, health check on every board; then the interlock test S8 on both disarmed builds and the
timing (`timing/bram/patch_trial.py s8|measure --board E [--firmware analog]`).

**Applied 2026-12-15:** no reservations, dry run, apply; 9 ReadyState, 9 available; health A–I 9/9 PASS. S8 on board E:
digital v4 disarmed 16/16, analog v5 disarmed 14/14 (`timing/data/2026-12-15_s8_*_board_E/`), health PASS. Timing:
analog patches 0.049 s per circuit with 2 ms windows (full 0.219 s), 1.151 s with 1.1 s windows (full 1.314 s)
(`timing/data/2026-12-15_patch_analog_board_E/`). Production check: 48 random circuits through bgm's backend, patch vs
full uploads: 44/48 equal to the simulator both ways; the other 4 differ on every run with either upload
(`timing/data/2026-12-15_model_check_board_E/`). Found and fixed on the way: the USB receive hang (journal 31).

Rollback: `../icefarm_names/compose.override.names.yml` (v3 digital, no patch states) and `ICEFARM_OVERRIDE` in
`../../icefarm_up.sh`.
