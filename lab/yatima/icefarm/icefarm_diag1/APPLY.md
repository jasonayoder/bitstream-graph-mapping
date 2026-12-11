# diag1 worker image (firmware-hang debugging, journal 27) — APPLIED 2026-12-11

`bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1` = `v2-tone5-stream2-tone2-tone3` +
- `UploadState.py` (diff against `UploadState.py.orig` = iCEFARM 0.1.16): **observation-only raw-line log**. With
  `ICEFARM_RAWLOG_DIR` set, every line a board sends, and the worker's `wait_ready` / `write_start` / `write_end` steps,
  are appended with a Unix timestamp to `<dir>/<serial>.log` (rotated at 64 MB to `.1`). While the worker waits more
  than 20 s for the ready line or a result, it logs `stall_ready` / `stall_result` every 20 s with the not-yet-terminated
  input buffer (`partial=`), `in_waiting` and whether the reader thread is alive. The waits still last forever; no line is
  handled differently. Unset `ICEFARM_RAWLOG_DIR` = upstream behaviour.
- `tone4b.uf2` (`firmware/out/tone4_b_t1d.uf2`, sha256 639ef28a…) and `tone4r.uf2` (`tone4_r_t1d.uf2`, sha256 16d4eb34…)
  next to the unchanged tone3 `tone.uf2` (sha256 9f9c3e95…). Source `firmware/tone4_fw/`, build `firmware/build_tone4.sh`:
  - tone4b: the `Waiting for bitstream transfer` ready line is written with the blocking `cdc_write_all` (H7).
  - tone4r: the FPGA is held in reset (`ice_fpga_stop`, CRESET low) right after the timed window, before the result and
    ready lines are written (H4). The next load takes it out of reset as before.

The override picks the `tone` firmware through `ICEFARM_TONE` and bind-mounts `runs/icefarm_rawlog` (untracked) as
`/rawlog` (files are root-owned, mode 666; the directory is the user's, so they can be deleted):

| Override | `tone` state firmware |
|---|---|
| `compose.override.diag1-tone3.yml` | tone3 (unchanged) |
| `compose.override.diag1-tone4b.yml` | tone4b (blocking ready line) |
| `compose.override.diag1-tone4r.yml` | tone4r (FPGA in reset before reporting) |

Build: `docker build -f Dockerfile.diag1 -t bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1 .` (in this folder).
Offline test: the patched `Reader` against a pseudo-terminal inside the image (lines logged, a stall logs the partial
line `'USB Reconn'`, the wait ends when the rest arrives).

Apply (user go-ahead 2026-12-11; stop experiments, no reservations; dry run first):
```bash
C="docker compose -p icefarm -f $HOME/Desktop/claude-swarm-icefarm/iCEFARM/docker/compose.yml -f lab/yatima/icefarm/icefarm_diag1/compose.override.diag1-<fw>.yml"
$C up -d --no-deps --no-build --pull never --dry-run worker    # then without --dry-run
```
then 9 ReadyState, 9 `available`, health check on all 9 boards.

Rollback: the same with `../icefarm_tone3/compose.override.tone3.yml` (image `v2-tone5-stream2-tone2-tone3`).
