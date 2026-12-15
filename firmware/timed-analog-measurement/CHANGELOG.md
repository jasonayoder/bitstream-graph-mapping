# timed-analog-measurement — version history

The firmware was developed in generations, each its own folder until 2026-12-12; only the latest is kept (the older
sources are in git history, their binaries in the rollback worker images under `lab/yatima/icefarm/`).

| Version | Former name | Date | What it added |
|---|---|---|---|
| v1 | `tone_fw` (`tone.uf2`) | 2026-11-27/28 | Thompson-style tone task: tone header, PWM tone on FPGA pin 26, per-segment high time / edges, interlock, own CDONE check, ADC1 + ADC3 streaming; dithered tone (`tonesrc=gpout`) |
| v2 | `tone2_fw` | 2026-12-05 | input-free mode (`tonesrc=none`) and per-segment ADC1 variance (variance maximisation) |
| v3 | `tone3_fw` | 2026-12-09 | die temperature before/after the window (`temp0=`/`temp1=`; later found to be contaminated by FPGA activity, never recorded) |
| **v4** | `tone4_fw` (`tone4.uf2`) | 2026-12-12 | **the USB output fix** (journals 28/29): every line its own USB burst, no burst ending on a full 64-byte packet — the board could otherwise hang the worker after a 628/756/884-byte result line. The hang-study variants (blocking ready line, FPGA held in reset) were removed after the study. Deployed in the `timed-analog-measurement` state. |
| v5 | — | 2026-12-15 | **patch uploads** (WORKLOG item 15, `patch.h` from `firmware/common/`): a full bitstream that passes the interlock becomes the board's base; `P n= base= crc=` + a patch rebuilds a bitstream from it (refused unless both CRC-32s match); `fw=5` on the result line. Full uploads unchanged. Flashed by the state `timed-analog-measurement-patch` (bgm `upload: patch`), disarmed twin `-patch-t0`. |

Renamed to `timed-analog-measurement` on 2026-12-12 (WORKLOG item 2); the code of v4 is unchanged by the rename
(identical function list and sizes; only the embedded program name differs).
