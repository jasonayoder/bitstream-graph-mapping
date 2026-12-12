# tone4 worker image — the `tone` firmware with the USB output fix (journal 29)

`bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4` = the diag1 image (raw-line log, journal 28) + `tone4.uf2` as the
`tone` state's default `tone.uf2`. tone4 = `firmware/timed-analog-measurement` build `tone4_t1d` (armed + diagnostic codes, like the
tone3_t1d it replaces), sha256 a5940580…; the fix (`TX_SAFE`, on by default): every line the firmware sends is its own
USB burst and no burst ends on a full 64-byte packet, so a lost zero-length packet can no longer hold back the ready line
and hang the worker. Code otherwise = tone3 (`TX_SAFE=0` gives tone3 behaviour, build `tone4_x3_t1d`).

Build: `docker build -f Dockerfile.tone4 -t bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4 .` (in this folder).

Checks before the image (2026-12-12): tone regression with the identical code (tone4s) on board I — H4 with the gpout
and with the pwm tone source, H11 runner, ADC1 check, VarMax smoke, pulse-count check vs. the tone3 reference: all
pass; length test 0/26 hangs; 600-evaluation replay 0 hangs. Two clean rebuilds byte-identical; host test passes.

Applied 2026-12-12 (user go-ahead): dry run, then
`docker compose -p icefarm -f <compose.yml> -f compose.override.tone4.yml up -d --no-deps --no-build --pull never worker`;
9 ReadyState, 9 available, health 9/9; H4 passes; length test — see journal 29.

Rollback: `../icefarm_diag1/compose.override.diag1-tone3.yml` (same base image, unchanged tone3 firmware).
