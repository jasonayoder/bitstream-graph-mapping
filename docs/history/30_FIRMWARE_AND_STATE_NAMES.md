# 30 Firmware and worker states renamed after what they do (2026-12-12)

WORKLOG item 2. The firmware folders recorded the order things were written (`tone3_fw`, `stream2_fw`,
`pulse_count_v2` variant `s3e`), not what they do. After a review (`firmware/REVIEW_2026-12-12.md`) the user chose the
names and later asked that the iCEFARM worker states and bgm backends carry the same names, for consistency.

## Names
| Firmware folder / worker state / bgm backend | Was | What it does |
|---|---|---|
| `timed-analog-measurement` | `tone4_fw` / `tone` / `tone` | timed segments with an optional tone into FPGA pin 26; measures pin 27's high time, edges, ADC voltage (analog tone, frequency, variance tasks) |
| `clocked-digital-stream` | `stream3_fw` / `stream` / `stream` | steps the FPGA clock one cycle at a time, one input bit per cycle, samples the output(s) (digital tasks) |
| `edge-counter-10ch` | `pulse_count_v2` s3f / `pulsecount_v2` / — | 10-channel edge counter (legacy runs; reference design) |
| `upstream-pulse-count` | `pulse_count_orig` / iCEFARM's `pulsecount` (unchanged) / — | iCEFARM's own firmware (health check; toolchain reference) |

## What changed
- **Firmware** (`firmware/`): one folder per family with a README (what, why, how it connects), a CHANGELOG (the
  former generations as versions) and a `build.sh`; only the latest version is kept (`tone_fw` … `tone3_fw`,
  `stream_fw`, `stream2_fw`, the hang-study switches and the pulse_count_v2 development variants retired — git history
  and the rollback images keep them). The renamed builds contain the identical code of the deployed ones (same function
  list and sizes; only the embedded program name differs); every family builds reproducibly (`firmware/repro_check.sh`).
  Firmware test scripts moved to `tools/firmware_trials/` (historical) and the health check wrapper to
  `tools/hardware_checks/`.
- **Worker image** `bmc/icefarm:bgm-names-1` ([icefarm_names](../../lab/yatima/icefarm/icefarm_names/APPLY.md)): the
  three states renamed (plugin modules, config settings `ICEFARM_TIMED_ANALOG_MEASUREMENT` …, firmware files); applied
  and the default override; rollback = the txsafe image (old names).
- **bgm**: backends `timed-analog-measurement` and `clocked-digital-stream` (classes renamed, old class names kept as
  aliases); the former names `tone` and `stream` are translated on load (`bgm.backends.BACKEND_ALIASES`), so old
  configs and run directories keep working; `BGM_OLD_STATE_NAMES=1` makes bgm reserve the old states (rollback image).
  All configs, examples, tools, tests and current docs use the new names.

## Verification (board I, image bgm-names-1; health check after every step)
| Step | Result |
|---|---|
| apply: 9 ReadyState, 9 available | health 9/9 |
| exact-length USB test, `timed-analog-measurement` (1 round: 628/756/884 + controls) | 0 hangs |
| exact-length USB test, `clocked-digital-stream` (calibration + 1 round) | 0 hangs |
| H4 (tone through `timed-analog-measurement`) and H1 (`clocked-digital-stream` = model bit for bit) | 2/2 pass |
| H11 (tone-analog task through `bgm run` — the config's backend name end to end) | pass |
| route B (`edge-counter-10ch`: 10 channels, 1 s and 100 ms windows) | 30/30 channel checks (first attempt: reservation refused while the board was still re-flashing after H11 — `route_b_test.py` now retries) |
