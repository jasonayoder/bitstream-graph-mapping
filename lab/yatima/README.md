# Lab: yatima (the local machine, iCEFARM and the boards)

Everything specific to THIS lab lives in this folder: the host, the boards, the iCEFARM stack and its images, start-up
and recovery. The rest of the repository is lab-independent (`bgm` talks to any iCEFARM through its client). Another lab
would get its own `lab/<name>/` with the same files. Current state of the work: [`STATUS.md`](../../STATUS.md).
General hardware safety rules (pins, interlock, health checks): [`docs/guide/operations.md`](../../docs/guide/operations.md).

| File | What |
|---|---|
| [`boards.yaml`](boards.yaml) | the boards: letter → serial, wiring, quirks (the only place serials are listed); H removed 2026-12-18, entry kept |
| [`icefarm-startup.md`](icefarm-startup.md) | bringing iCEFARM back after a reboot / crash, step by step |
| [`icefarm_up.sh`](icefarm_up.sh) | the start-up script (plan → `--go` → `--health`) |
| [`icefarm/`](icefarm/README.md) | worker image overlays: Dockerfiles, state parsers, firmware UF2s, compose overrides, apply/rollback notes |
| [`bgm-docs.service`](bgm-docs.service) | the documentation site on yatima (user service, `mkdocs serve`, http://127.0.0.1:8008, live reload) |

## Host
- **yatima**: Ubuntu 22.04 x86_64, Intel i5-2400 (non-ECC RAM), Docker. User `yoder1` (groups `dialout`, `docker`; no
  password-less sudo).
- Repository: `~/Desktop/bitstream-mapping-claude`; Python venv `.venv312` (Python 3.12, `bgm` editable, `icefarm` 0.1.16
  client, pyribs 0.12.2, DEAP 1.4). IceStorm tools in `/usr/local/bin` (`icebox.py` there too).
- Untracked local data: `build/` (legacy run data, ~0.5 GB), `runs/` (bgm runs), `refs/` (datasheets, re-download from
  `docs/history/REFERENCES_INDEX.md`), `firmware/out/` (firmware builds).
- **Memory:** a RAM fault (2026-12-02, corrupted words above ~19 GB in use, segfaults in unrelated programs) stopped all
  hardware work until 2026-12-07, when the bad module was removed: **15 GB now**, `tools/host/memchk.py 12` = 0 mismatches.
  Evidence: [history/19](../../docs/history/19_HOST_RAM_FAULT.md). `tools/host/hw_guard.sh` (segfaults since 2026-12-07,
  ≥ 8 GB available) still runs before hardware stages; keep memory use moderate (no parallel heavy jobs).
- **Documentation site:** `systemctl --user status bgm-docs` serves the docs at http://127.0.0.1:8008 (localhost only:
  no authentication; the repository is private). From another machine: `ssh -N -L 8008:127.0.0.1:8008 yoder1@yatima`,
  then open http://localhost:8008. Linger is enabled for `yoder1`, so it runs without a login and after reboots.
- Push to GitHub with the gh credential helper (`git config --global credential.https://github.com.helper
  '!/snap/bin/gh auth git-credential'`); never paste tokens.

## Boards
Eight **pico2-ice** (A–G and I; nine until H was taken out on 2026-12-18) (tinyVision.ai; RP2350B + iCE40UP5K-SG48 — not RP2040 pico-ice) on Realtek RTS5411 USB hubs, each
`2e8a:0009` "Pico" (CDC serial + "Reset" interface) while running iCEFARM firmware. Letters, serials and notes:
[`boards.yaml`](boards.yaml). In short: **I** is the only analog-wired board (pin 27 → ADC1); **C** is ~4× slower in short feedback loops (not in long rings, journal 33);
A, B, D carried the legacy runs. Analog wiring (channels, parts, procedure, diagrams): [docs/reference/analog-wiring.md](../../docs/reference/analog-wiring.md); wiring evidence and the J3 pinout: [docs/reference/j3-wiring-evidence.md](../../docs/reference/j3-wiring-evidence.md),
[docs/figures/pico2ice_J3_wiring.png](../../docs/figures/pico2ice_J3_wiring.png).
- **New board:** a pico2-ice with tinyVision factory firmware (`1209:b1c0`, product "Board_in_FS_mode") is ignored by the worker — plug it in with
  BOOT (SW1) held; the worker flashes its default firmware. Add it to `boards.yaml`.
- **Never plug an RP2040 pico-ice into this host while the worker runs** (its `pico-ice` model name is accepted, the
  flash fails, the board is marked `broken`, 2026-12-05).
- Never open `/dev/ttyACM*` directly: the worker owns the boards.
- **Removing a board** (done for H on 2026-12-18: marked `removed`, iCEFARM sees 8 boards, health 8/8 PASS; the worker's
  database still lists H as `available` until the next worker restart — harmless, bgm never reserves a removed board): do not start
  multi-board runs that could still be running when it is unplugged (ask the user). Once it is gone: in `boards.yaml`
  add `removed: <date>` to its entry and **never delete the entry** (old results map serials to letters through it);
  naming its letter is then an error, and configs/tools that say `all` (every board not removed — the nine-board
  configs and `tools/studies/{ring_oscillators,divider_chain}.py`) use the remaining boards. Then check that iCEFARM
  lists the remaining boards as available (`lab/yatima/icefarm_up.sh` plan), health-check them (`--health`), update
  the board count here, in STATUS and in the docs that say "nine boards", and compare studies across the change only
  on the boards both sides share.

## iCEFARM stack
| Container | Image | Port | Notes |
|---|---|---|---|
| `icefarm-db-1` | postgres | 5433 | device table: `docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select id, device_status from device order by id;"` |
| `icefarm-control-1` | `evolvablehardware/icefarm:all` (0.1.16) | 8080 | clients talk to this; debug panel http://localhost:8080 |
| `icefarm-worker-1` | **`bmc/icefarm:bgm-v4-1`** (since 2026-12-15: clocked-digital-stream v4 — patch uploads — in production, timed-analog-measurement v4 unchanged plus v5 in `timed-analog-measurement-patch`, disarmed twins `clocked-digital-stream-t0` / `timed-analog-measurement-patch-t0`, edge-counter-10ch; WORKLOG item 15, journal 31) | 8081 | owns the boards (privileged, `/dev` and `/run/udev` mounted); raw-line log of every board in `runs/icefarm_rawlog/<serial>.log` |
| `icefarm-flyway-1` | flyway | — | migrations; exits 0 (normal) |

- Compose project **`icefarm`**, base file `~/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml` (not
  `~/Desktop/iCEFARM`, an older 0.1.15 checkout), plus the applied override
  [`icefarm/icefarm_v4/compose.override.v4.yml`](icefarm/icefarm_v4/compose.override.v4.yml)
  (since 2026-12-15: patch uploads in production; `icefarm_v4/APPLY.md`).
  Rollbacks: `icefarm_patch/` (the 2026-12-14 trial), `icefarm_names/` (worker states renamed after their firmware; the USB hang fix in all bgm firmwares; the
  raw-line log of diag1), `icefarm_txsafe/` (same firmware code, old state names `tone`/`stream`/`pulsecount_v2` — bgm then needs
  `BGM_OLD_STATE_NAMES=1`), `icefarm_tone4/`, `icefarm_diag1/compose.override.diag1-tone3.yml`.
- Worker states (each flashes its own RP2350 firmware, `firmware/<same name>/`): `timed-analog-measurement` (tone
  tasks, VarMax, pulse count / oscillation; formerly `tone`), `clocked-digital-stream` (digital tasks, `outs=`;
  formerly `stream`), `edge-counter-10ch` (formerly `pulsecount_v2`), and iCEFARM's own `pulsecount` (health check)
  and `variance` (not used). Image history
  and rollbacks: [`icefarm/README.md`](icefarm/README.md).
- Restart policy is `no`: **after a reboot nothing starts by itself** → [`icefarm-startup.md`](icefarm-startup.md)
  (`lab/yatima/icefarm_up.sh`, then `--go`, optionally `--health`).
- **Any `docker compose` command needs `-p icefarm`, the applied override, `--no-build --pull never` and a `--dry-run`
  first.** Without `-p` Compose once started a second worker that re-flashed all boards (2026-11-27).
- Applying an image or restarting the worker **re-flashes all boards** (~20 s): stop experiments first; afterwards count
  9 `ReadyState` lines (`docker logs --since <start> icefarm-worker-1 | grep -c "state is now ReadyState"`; mind the
  timezone: use `--since <N>s`), check 9 `available`, run the health check on every board.
- Reservations are leased for 1 h; a killed client leaves a board `reserved` until the lease expires.
- Worker log: `docker logs icefarm-worker-1` (results and state changes per serial).

## Recovery
- **USB identities:** `2e8a:0009` "Pico" = iCEFARM default/pulsecount firmware (idle board); `1209:b1c0` "pico-ice" =
  our `tone`/`stream` firmware (pico-ice-sdk USB IDs), i.e. a board in use by a reservation — normal. tinyVision's factory
  firmware also uses `1209:b1c0` but with product "Board_in_FS_mode". So count `2e8a:` devices only when nothing is reserved.
- **Board stuck in `flashing_default`** after its reservation ended, still enumerating as `1209:b1c0` "pico-ice" (the
  bgm firmware hung; 2026-12-05 and 2026-12-10, the second time during a batch of long held-out evaluations, not
  reproducible on a rerun of the same elites; on 2026-12-11 two specific slow, erratic oscillators hung it, genomes in
  `results/2026-12-10_qd_oscillation_boardI/hang_elite_rank*.json`; reproduced 2026-12-11: ~2 % of uploads that follow
  those two circuits, journal 27; `tools/debugging/hang_repro.py` recovers automatically): `docker restart icefarm-worker-1`
  recovered it both times (restarts the existing container; re-flashes all boards; then counts + health checks as
  above). `usbreset` needs root. Last resort: replug with BOOT (SW1) held.
- **Do not use iCEFARM's own `variance` (VarMax) state:** it hung after one bitstream and left the board stuck.
- **Health check** of one board: `tools/hardware_checks/health_check_serial.sh <serial>` → `1/1 evaluations passed` (ring16,
  1.5 MHz ± band). All boards: `lab/yatima/icefarm_up.sh --health` or loop over `boards.yaml`.
- **Die-temperature fields** printed by the firmware are contaminated by FPGA activity and are not recorded (one
  exception since 2026-12-29: the quiet read of the pulse-ring design, see the linked rule)
  ([operations](../../docs/guide/operations.md#die-temperature-is-not-recorded-2026-12-10-binding)).

## Working agreements with the user (this lab)
- Hardware runs, firmware or image changes and anything that re-flashes boards need the user's go-ahead; offline work
  (building, simulating, analysis) does not.
- The user is often remote: small steps, stop at the first unexpected result, a health check after every hardware step.
- Show documentation links for approval before downloading anything.
