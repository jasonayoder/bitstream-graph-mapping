# bgm-names-1 worker image — states renamed after their firmware (WORKLOG item 2)

`bmc/icefarm:bgm-names-1` = `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4-txsafe` + the worker states renamed to
match the firmware they flash (the user's decision, 2026-12-12):

| State (new) | Former state | Firmware file in the image | Config setting |
|---|---|---|---|
| `timed-analog-measurement` | `tone` | `firmware/timed-analog-measurement/timed-analog-measurement.uf2` | `ICEFARM_TIMED_ANALOG_MEASUREMENT` |
| `clocked-digital-stream` | `stream` | `firmware/clocked-digital-stream/clocked-digital-stream.uf2` | `ICEFARM_CLOCKED_DIGITAL_STREAM` |
| `edge-counter-10ch` | `pulsecount_v2` | `firmware/edge-counter-10ch/edge-counter-10ch.uf2` | `ICEFARM_EDGE_COUNTER_10CH` |

iCEFARM's own states `pulsecount` (health check) and `variance` are unchanged. The firmware binaries are the builds
from `firmware/<family>/build.sh` (`timed_analog_measurement_t1d`, `clocked_digital_stream_t1`, `edge_counter_10ch`):
the same code as the previously deployed tone4 / stream3 / s3f (identical function lists and sizes), two clean builds
byte-identical, host tests passed. The raw-line log of the diag1 image stays.

Files: `TimedAnalogMeasurementState.py`, `ClockedDigitalStreamState.py`, `EdgeCounter10chState.py` (the former
ToneState / StreamState / PulseCountV2State with the new state, class and setting names), `reservable__init__.py`
(imports them), `Config.py` (the three new settings), the three `.uf2` files, `Dockerfile.names`,
`compose.override.names.yml`. The old plugin modules are removed in the image.

Build: `docker build -f Dockerfile.names -t bmc/icefarm:bgm-names-1 .` (in this folder; needs the txsafe image).
Check before applying: `docker run --rm --entrypoint sh bmc/icefarm:bgm-names-1 -c 'cd /usr/local/app && .venv/bin/python
-c "from icefarm.worker.device.state.reservable import get_registered_reservables as g; print(sorted(g()))"'` →
`['clocked-digital-stream', 'edge-counter-10ch', 'pulsecount', 'timed-analog-measurement', 'variance']`.

Applied 2026-12-12 (the user asked for the rename): dry run, then
`docker compose -p icefarm -f <compose.yml> -f compose.override.names.yml up -d --no-deps --no-build --pull never worker`;
9 ReadyState, 9 available, health 9/9; verification on board I — see the commit message / STATUS.

bgm side: the backends are now `timed-analog-measurement` and `clocked-digital-stream`; the former names `tone` and
`stream` are still accepted in configs (translated on load). Rollback: `../icefarm_txsafe/compose.override.txsafe.yml`
(old state names) — then run bgm with `BGM_OLD_STATE_NAMES=1`.
