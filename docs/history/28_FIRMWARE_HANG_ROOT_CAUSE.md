# 28 Firmware hang: the cause is the length of the result line, and the fix (2026-12-11/12)

Follows [27](27_FIRMWARE_HANG_PLAN.md) (evidence, reproduction, plan). User request of 2026-12-11: log the raw lines the
board sends (worker image change), then two firmware variants — the ready line written with a blocking write, and the
FPGA held in reset after each evaluation — to tell a buffer race (H7) from electrical interference by the circuit (H4).
All on board I; data in `results/2026-12-11_hang_rootcause/`, tool `tools/hang_repro.py` (modes `pairs`, `lengths`;
`report` now also tabulates hangs by result-line length).

## Result in one paragraph
The hang does not depend on the circuit; it depends on the **length of the result line**. Whenever the tone result line
has a length L ≡ 116 (mod 128) bytes (incl. CRLF; seen for 628, 756, 884), the upload after it hangs: **8/8**, versus
**0/561** after every other length (tone3 firmware). The board's output stops after exactly `IDLE\r\n` + `USB Co` — at
byte L + 12, a multiple of 128 — and nothing more arrives; the last 64 bytes, which end with the ready line
`Waiting for bitstream transfer`, never reach the worker, so the worker waits forever. Constant 0 hangs as reliably as the
glitchy rank 391 when its line has such a length. The two "hang genomes" of journal 27 only mattered because their edge
counts sometimes produce a 756-byte line. Neither requested variant helps (both still hang at L = 756): **H4 (electrical)
is refuted, and H7 as stated (a ready line dropped by the non-blocking write) is not the mechanism.** The fix `tone4_s`
(no burst ends on a full packet) removes the hang: 0/26 critical uploads and 0/600 in the replay protocol.

## What was built
- **Worker image `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1`** ([lab/yatima/icefarm/icefarm_diag1](../../lab/yatima/icefarm/icefarm_diag1/APPLY.md)):
  observation-only raw-line log in iCEFARM's `UploadState` (every line with a timestamp, the worker's wait/write steps,
  and every 20 s of a stalled wait the not-yet-terminated input — `partial=` — and the port's `in_waiting`). The waits
  and the parsing are unchanged. Plus the variant UF2s, selectable through `ICEFARM_TONE` (one compose override each).
- **Firmware `firmware/tone4_fw`** (= tone3 + compile switches; `firmware/build_tone4.sh`): `tone4_b` READY_BLOCKING
  (ready line via the blocking `cdc_write_all`), `tone4_r` FPGA_OFF_AFTER_EVAL (`ice_fpga_stop`, CRESET low, right after the
  timed window, before any reporting), `tone4_s` TX_SAFE (the fix candidate below; built, not yet run on hardware).

## Runs (board I, unchanged tone3 firmware unless noted)
| Session | Protocol | Hangs | Result-line length before each hang |
|---|---|---|---|
| `pairs_tone3` | rank 391 then constant 0, 200 pairs | **0 / 400** | — (rank 391 gave 753–766 bytes, but never 756) |
| `replay_tone3` | journal 27's R1 replay (6 conditions, random order), stopped after 146 evaluations | 2 | 756, 756 (both after rank 391) |
| `lengths_tone3` | constant 0 only; stimuli chosen to give exact line lengths; 3 rounds × 7 lengths | 6 | 628, 628, 756, 756, 884, 884 |
| `lengths_tone4b` | the same, blocking ready line | 1 | 756 (also: 757 ok, 885 ok) |
| `lengths_tone4r` | the same, FPGA in reset before reporting | 1 | 756 (also: 692 ok ×2, 757 ok) |

Every hang has the same raw-log signature (`rawlog_stalls.txt`, 10 stalls): the result line, `IDLE`, then
`stall_ready … in_waiting=0 reader_alive=True partial='USB Co'`. Controls with L ≡ 52 (mod 128) — 692 and 820, whose
tail is also a whole number of 64-byte packets — did not hang (0/3), nor did 629, 755, 757 or 885. Every hang was
recovered automatically (worker restart; health check 9/9 after each).

The phase-A null result (0/400 with the pairs protocol, where the baseline predicted ~6) is explained: in that session rank
391 never produced a 756-byte line. The 3 % "rate after rank 391" of journal 27 is the frequency of that length.

## Mechanism (consistent with all observations; the device side is inferred, not observed)
After a result of L bytes (512 < L ≤ 1024) the firmware queues 76 bytes of status lines within microseconds
(`IDLE`, `USB Connected :)`, `USB Reconnected :)`, `Waiting for bitstream transfer`; 6 + 18 + 20 + 32). TinyUSB's CDC
class (pico-sdk TinyUSB 0.18.0; TX FIFO and endpoint buffer 512 bytes each) sends the first 512 bytes as one transfer and
the remaining L − 512 + 76 bytes as a second one. For L ≡ 52 (mod 64) that second transfer is a whole number of full
64-byte packets, so the burst needs a closing zero-length packet. On the host, Linux `cdc-acm` reads into 128-byte buffers
and hands data on only when a buffer is full or a short/zero-length packet arrives. For L ≡ 116 (mod 128) the burst ends
in the middle of such a buffer: 128-byte buffers up to byte L + 12 (ending in `USB Co`) are delivered; the final 64 bytes
(`nnected :)\r\nUSB Reconnected :)\r\nWaiting for bitstream transfer\r\n` — exactly 64) wait in a half-full buffer for
the zero-length packet, which evidently never arrives. The firmware has sent everything and waits for a bitstream; the
worker waits for the ready line: deadlock. (For L ≡ 52 mod 128 the burst ends on a buffer boundary, so a missing
zero-length packet does no harm — matching the controls.) TinyUSB's code does try to queue the zero-length packet after a
full-packet transfer; whether it is not sent by the RP2350 port or lost on the way was not determined (that would need a
USB analyser or device-side breadcrumbs). The fix below does not depend on that answer.

This also explains journal 27's evidence: firmware alive (it is in its normal wait loop), no worker thread blocked writing
(the worker is waiting for the line), rare (one length in 128, and only lengths that the circuit's counts happen to
produce), "follows specific circuits" (their counts give the critical length with a few % probability), 0 hangs in the
10,016 short training evaluations (likely because their 6-segment lines are about 450–500 bytes — at 11 segments rank
391 gives ~756 — so they fit in one transfer that ends with a short packet; inferred, the training lines were not logged).

## Corrections to journal 27
- H4 (the running circuit disturbs USB electrically): refuted — constant 0, and tone4r with the FPGA held in reset, hang
  the same way.
- H7 as stated (the non-blocking write drops the ready line when the FIFO is full): not the mechanism — the residue after
  a 756-byte line is ~250 bytes, the status lines fit, and the blocking ready write (tone4b) still hangs. The ready line is
  sent; it is held up on the host behind a missing zero-length packet.
- The worker-thread diagnosis ("no thread blocked in `write()`") looked only at syscalls whose first argument is the tty's
  file descriptor; pyserial waits for a full write in `select()`, which that check would not have seen. The raw log now
  settles it directly: the worker waits in `waitUntilReady()`.

## Fix: `tone4_s` — verified on hardware (2026-12-12, user go-ahead)
| Session | Protocol | Hangs |
|---|---|---|
| `lengths_tone4s` | exact lengths, 10 rounds: 628/756/884 + controls 692/757 (50 evaluations) | **0** — 26 uploads after a critical line (628 ×10, 756 ×10, 884 ×6; tone3: 1 hang per such upload) |
| `replay_tone4s` | journal 27's R1 replay, 100 rounds × 6 conditions (600 evaluations) | **0** (tone3: 4/600; with the raw log 2/146) — incl. 7 uploads after a 756-byte line |

After a critical line the raw log now shows the complete `IDLE` / `USB Connected` / `USB Reconnected` /
`Waiting for bitstream transfer`. Results and timing are unchanged (~3.6 s per short evaluation, 8.3 s held-out).
Reproducibility: two clean rebuilds of `tone4_s_t1d` are byte-identical and differ from the flashed file only in the
embedded build date; the host test passes (`tone_parse.h` / `interlock.h` unchanged from tone3). Not yet run: the
hardware regression stages of the tone task (tone drive on pin 26, gpout dithering) — tone4_s changes only the USB
output path, but they are due before it becomes the `tone` firmware.

### What tone4_s changes (design)
`tone4_s` (TX_SAFE): every line goes through one helper that (a) waits (≤ 200 ms) until the TX FIFO is empty and the CDC
IN endpoint (0x82) is idle, so each line is its own burst, and (b) pads a line whose length is a multiple of 64 with one
space before CRLF, so every burst ends with a short packet and no zero-length packet is ever needed. The status lines
(non-blocking in tone3) go through the same helper. In the image as `tone4s.uf2`; override
`compose.override.diag1-tone4s.yml`. Remaining: the hardware regression stages, then rename to tone4 and make it the
`tone` firmware (new image tag); the same fix for stream2 / pulse_count_v2.

## Consequences
- **Other firmwares probably share the bug:** stream2 and pulse_count_v2 use the same write pattern (result, then
  non-blocking `IDLE` / `USB Connected` / `Waiting for bitstream transfer`, checked in their `main.cpp`); a result line of a
  critical length would very likely hang them too. The 2026-12-05 hang (not
  reproducible then) may be this. Not checked yet.
- Until the fix is deployed, any tone run can hang when a result line hits a critical length; `hang_repro.py`-style
  automatic recovery or the planned worker-side result timeout (journal 27, phase 4) limits the damage.
- Upstream: report to iCEFARM (the worker waits forever; same firmware pattern in its default firmwares) and, once
  localised, possibly to TinyUSB.

## State at the end of the session (2026-12-12)
Worker image `…-tone3-diag1` with **tone4s** (the fix) in the `tone` state (`compose.override.diag1-tone4s.yml`; the
raw-line log keeps running into `runs/icefarm_rawlog/`, untracked). 9/9 boards available, health 9/9. Back to the
unchanged tone3 firmware: `compose.override.diag1-tone3.yml`; image without the log:
`lab/yatima/icefarm/icefarm_tone3/compose.override.tone3.yml`.
