# clocked-digital-stream — version history

Generations were separate folders until 2026-12-12; only the latest is kept (older sources in git history, binaries in
the rollback worker images under `lab/yatima/icefarm/`).

| Version | Former name | Date | What it added |
|---|---|---|---|
| v1 | `stream_fw` | 2026-12-02 | cycle-synchronous digital testing: stepped FPGA clock, one input bit per cycle, pin 27 sampled after every edge; zero start (no clock edge before cycle 0) |
| v2 | `stream2_fw` | 2026-12-03 | multi-output sampling (`outs=`, up to 9 pins) and the die temperature `temp_c=` (contaminated, never recorded) |
| **v3** | `stream3_fw` (`stream3.uf2`) | 2026-12-12 | **the USB output fix** (journal 29): one USB burst per line, no burst ending on a full 64-byte packet — the unfixed v2 hung the worker after every 628/756/884-byte result line (4/4). Deployed in the `clocked-digital-stream` state until 2026-12-15. |
| v4 | — | 2026-12-14 | **patch uploads and the on-board BRAM bench** (WORKLOG item 15, `patch.h`): a full bitstream that passes the interlock becomes the board's base; `P n= base= crc=` + a patch rebuilds a bitstream from it (refused unless both CRC-32s match); `R k= seed= bytes=` makes the RP2350 alone change BRAM contents and reprogram k times. Full uploads unchanged. `fw=4` on the result line (2026-12-15). Trial in `clocked-digital-stream-patch` (2026-12-14); **deployed in the `clocked-digital-stream` state since 2026-12-15** (`lab/yatima/icefarm/icefarm_v4/`), patch uploads bgm's default for digital runs. |

Renamed to `clocked-digital-stream` on 2026-12-12 (WORKLOG item 2); the code of v3 is unchanged by the rename
(identical function list and sizes).
