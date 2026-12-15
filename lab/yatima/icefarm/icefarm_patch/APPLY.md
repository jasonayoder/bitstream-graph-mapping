# bgm-patch-1 worker image — trial states for clocked-digital-stream version 4 (WORKLOG item 15)

`bmc/icefarm:bgm-patch-1` = `bmc/icefarm:bgm-names-1` + two trial states for **clocked-digital-stream version 4**
(patch uploads and the RP2350-only block-RAM bench, `firmware/clocked-digital-stream/patch.h`):

| State | Firmware file in the image | Config setting | Build |
|---|---|---|---|
| `clocked-digital-stream-patch` | `firmware/clocked-digital-stream-patch/clocked-digital-stream-patch.uf2` | `ICEFARM_CLOCKED_DIGITAL_STREAM_PATCH` | `clocked_digital_stream_t1` (armed), sha256 `727b0dc5…` |
| `clocked-digital-stream-patch-t0` | `…/clocked-digital-stream-patch-t0.uf2` | `ICEFARM_CLOCKED_DIGITAL_STREAM_PATCH_T0` | `clocked_digital_stream_t0` (**disarmed**: never drives the FPGA input), sha256 `23f766e6…`; for the interlock test S8 |

Every other state and its firmware is unchanged. In particular `clocked-digital-stream` still flashes version 3
(sha256 `b4322a69…`, checked in the image), so production digital runs are not affected. A board only gets version 4
when a client reserves it in one of the two trial states (bgm: `backend.params.upload: patch`, or
`timing/bram/patch_trial.py`).

Files: `ClockedDigitalStreamPatchState.py` (both states; it reuses the result-line parser of `ClockedDigitalStreamState`),
`reservable__init__.py` (imports them), `Config.py` (the two settings), the two `.uf2` files, `Dockerfile.patch`,
`compose.override.patch.yml`.

Checks before applying (2026-12-14):
- firmware: `firmware/repro_check.sh clocked-digital-stream` → REPRODUCIBLE; host tests
  (`tests/slow/test_firmware_patch.py`, `test_stream2_probe.py`) pass: the firmware's patch code rebuilds exactly
  bgm's verified bytes and refuses wrong bases, results and unsafe bits; its bench changes only BRAM data and the checksum.
- image: `docker build -f Dockerfile.patch -t bmc/icefarm:bgm-patch-1 .` (in this folder), then the state list
  `['clocked-digital-stream', 'clocked-digital-stream-patch', 'clocked-digital-stream-patch-t0', 'edge-counter-10ch',
  'pulsecount', 'timed-analog-measurement', 'variance']`.

Apply (the user's go-ahead for M1, 2026-12-14): no reservations active, dry run, then
`docker compose -p icefarm -f <compose.yml> -f compose.override.patch.yml up -d --no-deps --no-build --pull never worker`;
9 ReadyState, 9 available, health check on every board. Then, before any evolved bitstream reaches the armed build,
the interlock test on the disarmed build: `timing/bram/patch_trial.py s8 --board E`.

**Applied 2026-12-14:** dry run, apply; 9 ReadyState, 9 available; health check A–I 9/9 PASS. Interlock test S8 on board E
(disarmed build): 16/16 — full bitstreams and patches that set an output-enable bit of pin 26 or 35 refused (4 + 4),
wrong base CRC, wrong result CRC, bad patch and bench parameters refused, good base, patch and bench accepted
(`timing/data/2026-12-14_patch_board_E/s8.json`); health PASS. Then the timing on the armed build (same folder).

Rollback: `../icefarm_names/compose.override.names.yml` (same command), and `ICEFARM_OVERRIDE` in `../../icefarm_up.sh`.
