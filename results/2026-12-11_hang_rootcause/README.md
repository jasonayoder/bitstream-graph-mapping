# The firmware hang's cause: the length of the result line (2026-12-11/12)

**Question.** The [reproduction](../2026-12-11_hang_repro/README.md) showed the board sometimes never sends its
"ready" line after certain circuits. Is that a firmware race (the ready line dropped from a full buffer) or electrical
interference by the running circuit? Two firmware variants were to tell them apart — and the board's raw output had
to be logged to see what really arrives.

**Setup.** Board I. A worker image that logs every raw line the board sends (observation only; image `…-diag1`).
Firmware tone3 (original) and three variants: **tone4b** writes the ready line with a blocking write; **tone4r**
holds the FPGA in reset (circuit off) before reporting; **tone4s** sends every line as its own USB burst that never
ends on a full 64-byte packet. Protocols ([`tools/debugging/hang_repro.py`](../../tools/debugging/hang_repro.py)): **pairs** (rank 391 then constant 0, 200
pairs), **replay** (the 6-circuit replay), and **lengths** — constant 0 only, with stimuli chosen so the result line
has an exact length (628, 756, 884 bytes and controls).

## Result
![Exact-length tests: after a stimulus aiming at a 628/756/884-byte line the next upload hung 6 of 7 times with tone3, also with the blocking-write and FPGA-in-reset variants, and never with the fix tone4s (0 of 30); after other lengths it never hung](hang_by_length.png)

| Session | Protocol | Hangs | Line length before each hang |
|---|---|---|---|
| `pairs_tone3` | rank 391 then constant 0, 200 pairs | 0 / 400 | — (rank 391 never produced a 756-byte line in this session) |
| `replay_tone3` | 6-circuit replay, stopped after 146 evaluations | 2 | 756, 756 |
| `lengths_tone3` | constant 0, exact lengths, 3 rounds | 6 | 628, 628, 756, 756, 884, 884 |
| `lengths_tone4b` | the same, blocking ready line | 1 | 756 |
| `lengths_tone4r` | the same, FPGA held in reset | 1 | 756 |
| `lengths_tone4s` | the fix, 10 rounds | **0** | — (26 uploads after a line of critical length) |
| `replay_tone4s` | the fix, full 600-evaluation replay | **0** | (tone3: 4 / 600) |

Every hang has the same raw-log signature ([`rawlog_stalls.txt`](rawlog_stalls.txt), 10 stalls): the result line, `IDLE`, then nothing
after the text `USB Co` — the output stops at a multiple of 128 bytes.

**Mechanism (device side inferred).** After a result line of L bytes the firmware queues 76 bytes of status lines,
the last being the ready line. The USB stack sends this as a burst; when L ≡ 116 (mod 128) — 628, 756, 884 bytes —
the burst ends on a full 64-byte packet and needs a closing zero-length packet, and it ends in the middle of one of
the host's 128-byte receive buffers. The zero-length packet never arrives, so the last 64 bytes — ending with
`Waiting for bitstream transfer` — wait in that half-full buffer forever: the board waits for a bitstream, the worker
for the ready line. Constant 0 hangs as reliably as rank 391 at those lengths; the "hang genomes" only mattered because
their edge counts sometimes give a 756-byte line.

**Conclusion.** Electrical interference is refuted (constant 0 and the FPGA held in reset hang the same way), and the
"dropped ready line" race is not the mechanism (the blocking write still hangs). The fix — no burst may end on a full
packet — removes the hang completely and was then applied to all bgm firmwares
([`2026-12-12_usb_fix_all_firmwares`](../2026-12-12_usb_fix_all_firmwares/README.md)). Full story:
[journal 28 — the cause is the length of the result line, and the fix](../../docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md);
reports for the upstream projects: [iCEFARM](../../docs/reports/icefarm-worker-hang.md),
[TinyUSB](../../docs/reports/tinyusb-cdc-zlp.md).

## Files
| File | What |
|---|---|
| [`hang_by_length.png`](hang_by_length.png), [`make_figure.py`](make_figure.py) | the figure above and the script that draws it from the `lengths_*` logs (counted by the length the stimulus aimed at; the journal counts by the measured length, hence 26 rather than 30 critical uploads for tone4s) |
| [`pairs_tone3.events.jsonl`](pairs_tone3.events.jsonl) | the pairs protocol (rank 391 / constant 0) |
| [`replay_tone3.events.jsonl`](replay_tone3.events.jsonl), [`replay_tone4s.events.jsonl`](replay_tone4s.events.jsonl) | the replay with the original firmware and with the fix |
| `lengths_tone3/4b/4r/4s.events.jsonl` | the exact-length tests per firmware |
| [`rawlog_stalls.txt`](rawlog_stalls.txt) | the raw-line log around each of the 10 stalls |
