# Route B: `pulsecount_v2` (APPLIED 2026-11-27 08:38) + `tone` (APPLIED 2026-11-27 21:32 EST)

**Current worker image (APPLIED 2026-12-01 ~21:45): `bmc/icefarm:v2-tone5-stream1`** = v2-tone5 + `stream` state
(StreamState.py, ICEFARM_STREAM config line, import, stream.uf2 = stream_t1 sha 1c1bbac9…), docs/17.
Apply: `$C -f compose.override.stream.yml up -d --no-deps --no-build --pull never --dry-run worker` first;
rollback: `compose.override.rollback-v2-tone5.yml`. Applying restarts the worker = re-flashes all 8 boards
(stop running experiments first, then check 8 `[ReadyState]` lines).

**Current worker image (2026-11-28 22:11): `bmc/icefarm:v2-tone5`** (compose.override.yml): base + pulsecount_v2 +
`tone` state (ToneState.py with high_ns, tone.uf2 = dithered-capable tone_t1d ca1782bf, env ICEFARM_TONE).
Rollback files: compose.override.rollback-v2-tone4.yml (→ v2-tone4), -v2-tone3, -v2-tone2, -v2-tone (PWM-only
tone firmware), compose.override.rollback-v2.yml (pulsecount_v2 only); base: no override.
**Readiness after a restart: count `[ReadyState] state is now` = 8 in `docker logs icefarm-worker-1`** — the
database can show the previous worker's "available" for a few seconds (seen 2026-11-28). Rollback to pulsecount_v2 only:
`compose.override.rollback-v2.yml` (image `bmc/icefarm:rollback-pulsecount-v2`); full rollback to the
original: the base command below without any override. Always `-p icefarm` and `--dry-run` first.


History (2026-11-27 08:38, superseded — see the current image above): the worker ran `bmc/icefarm:pulsecount-v2` (image d41685d5..., built on
`evolvablehardware/icefarm:all` = b98cc6cc..., which is also tagged `bmc/icefarm:backup-before-routeB`).
Verified: all 8 boards flash -> test -> available; original `pulsecount` unchanged (health checks 2/2);
`pulsecount_v2` returns all 10 channels (3 evaluations, 30/30, 1 s and 100 ms windows).

> History — **Firmware replaced 2026-11-26:** `pulse_count_v2.uf2` is now **s3e** (sha 63faf93d...): window header
> (one-shot) + layout 2 (GPIO 20, 22-30 = the measured RP2350 side of the 10 shared FPGA pins), verified
> on hardware via route A. The old bundled file was s3 (sha ec4bf3ff..., returns 0 on every reading,
> see `docs/05_FIRMWARE_V2.md`) and is kept as `pulse_count_v2_s3_BROKEN.uf2`. The overlay image
> `bmc/icefarm:pulsecount-v2` must be **rebuilt** before applying (it may still contain s3).
> (Later verified 2026-11-27 on hardware: `ch:` 30/30 via `firmware/route_b_test.py`.)

The overlay image `bmc/icefarm:pulsecount-v2` is built on the running `evolvablehardware/icefarm:all`
image and adds only:
- `PulseCountV2State.py`, the new state;
- one line in `Config.py` (`ICEFARM_PULSE_COUNT_V2`, optional);
- one import in `reservable/__init__.py`;
- the v2 firmware file (`pulse_count_v2.uf2` = s3e since 2026-11-26).

The `pulsecount` and `variance` states are unchanged. An offline import test in a container without
network or devices showed `['pulsecount', 'pulsecount_v2', 'variance']` registered.

The stack was started from `~/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml`.

## Apply (restarts ONLY the worker; db and control keep running)
**Doc error fixed 2026-11-27:** the earlier version of this command lacked `-p icefarm`. Run from any
directory, Compose then names the project after the folder ("docker") and starts a **second** worker
beside the real one. That happened once: for ~12 s it reflashed all 8 boards with the default firmware
and marked them "testing" in the database, then failed to bind port 8081 and was stopped. It was removed,
and the correct command below reset everything (logs: `build/routeB/`). Always dry-run first.
```bash
cd ~/Desktop/bitstream-mapping-claude/patches/icefarm_pulsecount_v2
docker build --pull=false -f Dockerfile.overlay -t bmc/icefarm:pulsecount-v2 .
C="docker compose -p icefarm -f $HOME/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml"
$C -f compose.override.yml up -d --no-deps --no-build --pull never --dry-run worker   # must say: icefarm-worker-1 Recreate
$C -f compose.override.yml up -d --no-deps --no-build --pull never worker
```
Pre-checks used: no reservations and all 8 boards available (`docker exec icefarm-db-1 psql -U postgres
-p 5433 -At -c "select id, device_status from device; select * from reservations;"`); the compose config
hash equals the running container's label (`$C config --hash worker`); the `.orig` files equal the
running container's files. After starting, the worker reflashes and tests every board (~10 s here); wait
until all 8 are "available".

## Rollback (same command without the override)
```bash
C="docker compose -p icefarm -f $HOME/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml"
$C up -d --no-deps --no-build --pull never --dry-run worker      # must say: icefarm-worker-1 Recreate
$C up -d --no-deps --no-build --pull never worker
```
If `evolvablehardware/icefarm:all` has been re-tagged since, the pre-route-B image is still
`bmc/icefarm:backup-before-routeB`.

## Effect while applied
Existing clients work as before. New clients can reserve `kind="pulsecount_v2"` with
`firmware/icefarm_v2_client.py` and get `{"pulses", "window_us", "ch"}` back, with an optional
window length per bitstream. Test: `ICEFARM_SERIAL=<one board> .venv312/bin/python firmware/route_b_test.py`.
