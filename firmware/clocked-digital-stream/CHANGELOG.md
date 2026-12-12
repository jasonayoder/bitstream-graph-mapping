# clocked-digital-stream — version history

Generations were separate folders until 2026-12-12; only the latest is kept (older sources in git history, binaries in
the rollback worker images under `lab/yatima/icefarm/`).

| Version | Former name | Date | What it added |
|---|---|---|---|
| v1 | `stream_fw` | 2026-12-02 | cycle-synchronous digital testing: stepped FPGA clock, one input bit per cycle, pin 27 sampled after every edge; zero start (no clock edge before cycle 0) |
| v2 | `stream2_fw` | 2026-12-03 | multi-output sampling (`outs=`, up to 9 pins) and the die temperature `temp_c=` (contaminated, never recorded) |
| **v3** | `stream3_fw` (`stream3.uf2`) | 2026-12-12 | **the USB output fix** (journal 29): one USB burst per line, no burst ending on a full 64-byte packet — the unfixed v2 hung the worker after every 628/756/884-byte result line (4/4). Deployed. |

Renamed to `clocked-digital-stream` on 2026-12-12 (WORKLOG item 2); the code of v3 is unchanged by the rename
(identical function list and sizes).
