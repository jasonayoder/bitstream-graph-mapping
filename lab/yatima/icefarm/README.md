# iCEFARM worker images on yatima (overlay chain)

Each folder is one overlay on the previous worker image: a Dockerfile, the state parser(s) copied into the image, the
firmware UF2 the state flashes, a compose override that selects the image, and an `APPLY.md` with the checks that were
run, the apply command and the rollback. Images are local only (`docker images bmc/icefarm`); rebuild from these folders.

| Image | Folder | What it adds | State |
|---|---|---|---|
| `bmc/icefarm:bgm-v4-1` | [`icefarm_v4/`](icefarm_v4/APPLY.md) | clocked-digital-stream v4 in production (patch uploads), timed-analog-measurement v5 as the patch option, disarmed twins for S8 | **applied 2026-12-15** (health 9/9; S8 16/16 digital, 14/14 analog on board E) |
| `bmc/icefarm:bgm-patch-1` | [`icefarm_patch/`](icefarm_patch/APPLY.md) | the trial state `clocked-digital-stream-patch` (clocked-digital-stream v4: patch uploads, on-board BRAM bench; WORKLOG item 15); all other states unchanged | rollback 0 (applied 2026-12-14 … 15) |
| `bmc/icefarm:bgm-names-1` | [`icefarm_names/`](icefarm_names/APPLY.md) | worker states renamed after their firmware: `timed-analog-measurement`, `clocked-digital-stream`, `edge-counter-10ch` | rollback 1 (applied 2026-12-12 … 2026-12-14) |
| `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4-txsafe` | [`icefarm_txsafe/`](icefarm_txsafe/APPLY.md) | the USB hang fix in the other bgm firmwares too: stream3 (`stream`), pulse_count_v2 s3f (`pulsecount_v2`) | rollback 2 (old state names: `BGM_OLD_STATE_NAMES=1`) |
| `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4` | [`icefarm_tone4/`](icefarm_tone4/APPLY.md) | tone4 (tone3 + USB hang fix) as the `tone` firmware | rollback 3 |
| `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1` | [`icefarm_diag1/`](icefarm_diag1/APPLY.md) | raw-line log (observation only) + hang-study firmwares tone4b/r/s selectable by override | rollback 4 (`diag1-tone3`) |
| `bmc/icefarm:v2-tone5-stream2-tone2-tone3` | [`icefarm_tone3/`](icefarm_tone3/APPLY.md) | tone3 firmware: tone2 + `temp0=`/`temp1=` (contaminated, not recorded) | rollback 5 |
| `bmc/icefarm:v2-tone5-stream2-tone2` | [`icefarm_tone2/`](icefarm_tone2/APPLY.md) | tone2 firmware: `tonesrc=none` (input-free), per-segment ADC1 variance | rollback 6 |
| `bmc/icefarm:v2-tone5-stream2` | [`icefarm_stream2/`](icefarm_stream2/APPLY.md) | stream2 firmware: multi-output `outs=` | rollback 7 |
| `bmc/icefarm:v2-tone5-stream1` | [`icefarm_pulsecount_v2/`](icefarm_pulsecount_v2/APPLY.md) (`compose.override.stream.yml`) | `stream` state (digital tasks) | rollback 8 |
| `bmc/icefarm:v2-tone5` … `v2`, `rollback-*` | [`icefarm_pulsecount_v2/`](icefarm_pulsecount_v2/APPLY.md) | `pulsecount_v2` (route B) and the `tone` state (Thompson task, dithering) | older rollbacks |
| `evolvablehardware/icefarm:all` (0.1.16) | — | upstream: `pulsecount`, `variance`, default firmware | base |

Apply / roll back (from the repository root; dry run first, no reservations active, stop experiments):
```bash
C="docker compose -p icefarm -f $HOME/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml -f lab/yatima/icefarm/<folder>/<override>.yml"
$C up -d --no-deps --no-build --pull never --dry-run worker    # then without --dry-run
```
Afterwards: 9 `ReadyState` lines, 9 `available`, health check on every board, and update `ICEFARM_OVERRIDE` in
`../icefarm_up.sh` plus the stack table in `../README.md`.
`*.orig` / `*.tone5` files and `pulse_count_v2_s3_BROKEN.uf2` are kept on purpose: they document earlier steps of the
chain (see that folder's `APPLY.md`). Paths inside the `APPLY.md` files predate the move from `patches/` (2026-12-11).
