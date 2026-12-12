# Starting iCEFARM (after a reboot or crash)

The 8 pico2-ice boards are owned by the iCEFARM stack on this machine. **Nothing restarts by itself after a
reboot**: all three containers have restart policy `no`. Use `tools/icefarm_up.sh` (it shows its plan and changes
nothing unless `--go` is given).

## TL;DR
```bash
cd ~/Desktop/bitstream-mapping-claude
tools/icefarm_up.sh                 # status + plan (USB boards, containers, applied image)
tools/icefarm_up.sh --go            # docker start db -> control -> worker, wait for 8 ready boards
tools/icefarm_up.sh --go --health   # same + ring16 health check on all 8 boards (~1 min per board)
```
Expected at the end: 4 lines for `icefarm-*` (db healthy, control up, worker up; flyway exited is normal),
`ReadyState lines since start: 8`, `devices available: 8`, and with `--health` "1/1 evaluations passed" per board.

## The stack
| Container | Image | Role | Network |
|---|---|---|---|
| `icefarm-db-1` | `postgres` | database (port **5433**); data in an anonymous volume on `/var/lib/postgresql` | host |
| `icefarm-flyway-1` | `flyway/flyway` | database migrations; runs once and exits (exit 0 is normal) | host |
| `icefarm-control-1` | `evolvablehardware/icefarm:all` | control server, **:8080** (clients talk to this) | host |
| `icefarm-worker-1` | **`bmc/icefarm:v2-tone5-stream2-tone2`** (applied 2026-12-05) | worker, **:8081**; owns `/dev/ttyACM0-7` (privileged, `/dev` + `/run/udev` mounted) | host |

- Compose project **`icefarm`**, base file `~/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml`, plus the
  **applied override** (currently `lab/yatima/icefarm/icefarm_names/compose.override.names.yml`; it sets the worker
  image and the firmware paths of the `timed-analog-measurement`, `clocked-digital-stream` and `edge-counter-10ch`
  states). Image history and rollbacks: `lab/yatima/icefarm/README.md`.
- Unrelated containers on this machine (not iCEFARM; leave alone): `minikube`, `ctlptl-registry`.
- Worker states used by this project: `pulsecount` (health check, iCEFARM's firmware), `timed-analog-measurement`
  (analog tone, frequency and variance tasks; formerly `tone`), `clocked-digital-stream` (digital tasks, `outs=`
  multi-output; formerly `stream`), `edge-counter-10ch` (formerly `pulsecount_v2`). The firmwares print die
  temperatures, which are contaminated by FPGA activity and never recorded (operations.md). Images and rollbacks:
  `patches/icefarm_pulsecount_v2/APPLY.md`, `patches/icefarm_stream2/APPLY.md`.

## Step by step (what the script does)
1. **USB:** `ls /dev/ttyACM* | wc -l` → 8 and `lsusb | grep -c 2e8a:` → 8. If fewer: replug the hub / power
   cycle the hub, wait 10 s, check again. (A board in the RP2350 ROM bootloader shows up as `2e8a:000f`; the
   worker normally flashes boards when it starts — if one stays missing, see `docs/history/04`.)
2. **Docker:** `systemctl is-active docker` (start with `sudo systemctl start docker`).
3. **Start the existing containers in order** (exactly the configuration that ran before; nothing is recreated):
   ```bash
   docker start icefarm-db-1        # wait until: docker inspect -f '{{.State.Health.Status}}' icefarm-db-1  -> healthy
   docker start icefarm-control-1
   docker start icefarm-worker-1    # the worker flashes the default firmware on all 8 boards (normal)
   ```
4. **Ready:** `docker logs --since <start time> icefarm-worker-1 2>&1 | grep -c "state is now ReadyState"` → 8, and
   `docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select id, device_status from device order by id;"`
   → 8 × `available` (the database lags a few seconds behind the log).
5. **Health check** each board: `tools/hardware_checks/health_check_serial.sh <serial>` → `1/1 evaluations passed`
   (serials in the [index](../index.md#boards)).

## If the containers are gone (e.g. `docker system prune`, re-install)
```bash
tools/icefarm_up.sh --compose          # Compose DRY RUN with project icefarm + the applied override
tools/icefarm_up.sh --compose --go     # compose up -d --no-build --pull never
```
- **Never** run `docker compose up` without `-p icefarm` (it once started a second worker that re-flashed all
  boards) or without the override file (the worker would be recreated from the upstream image without the
  bgm states). Never `--build` or `--pull`.
- The database is re-created empty if its volume is gone; flyway migrates it and the worker re-registers the
  boards (no project data lives in the iCEFARM database; reservations are short-lived).
- The images are local only (`docker images bmc/icefarm`): `v2-tone5-stream2` (applied), `v2-tone5-stream1`
  (rollback), `v2-tone5`, `rollback-*`. If an image is missing, rebuild it from `patches/icefarm_pulsecount_v2/`
  (`Dockerfile.overlay`, `Dockerfile.stream`) — with the user's go-ahead.

## After iCEFARM is up
- Interrupted legacy runs restart from their checkpoints (`tone/continuous.sh` / `tone/continuous_fabric.sh`,
  remove `build/evolve/<run>/STOP` first) — only with the user's go-ahead; **currently on hold for the host RAM
  fault** ([history/19](../history/19_HOST_RAM_FAULT.md)).
- bgm hardware runs/stages: `BGM_HW_SERIAL=<serial> .venv312/bin/python -m pytest -m hw tests/hw -x`.
- A stale reservation from a killed client blocks a board for up to 1 h; it shows as `reserved` in the device
  table. Ending it: `BaseAPI.end` from the client package, or wait for the lease to expire.

## Adding a board / foreign boards on the hub (2026-12-05)
- The worker only adopts devices whose udev `ID_MODEL` is `RP2350` (bootloader), `Pico` (iCEFARM firmware) or `pico-ice`
  (`iCEFARM/src/icefarm/utils/dev.py`). A new pico2-ice with tinyVision's factory firmware (`1209:b1c0`
  "Board_in_FS_mode") is ignored: hold its BOOT button (SW1) while plugging it in; the worker flashes the default
  firmware and adds it to the device table (board I, 28D025075881B72E, was added this way).
- **Do not plug an RP2040 pico-ice into this host while the worker runs:** its `pico-ice` model name is accepted, the
  worker reboots it into the RP2040 bootloader and tries to flash the RP2350 firmware, which times out → `broken`
  (happened 2026-12-05 with DE644812475F3937; flash not written). Unplug it; delete its row from the `device` table if
  wanted (`docker exec icefarm-db-1 psql -U postgres -p 5433 -c "delete from device where id='<serial>'"`).
- Boards not based on an RP2350 (e.g. iCEBreaker, FTDI `0403:6010`) are ignored by the worker.

## Optional: start automatically at boot (not done — user decision)
`docker update --restart unless-stopped icefarm-db-1 icefarm-control-1 icefarm-worker-1` would make Docker start
them at boot. Not applied: after a crash or power loss the boards should be checked before the worker
re-flashes them, and the order (db healthy before control/worker) is not guaranteed by restart policies.
