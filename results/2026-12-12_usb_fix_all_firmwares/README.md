# The USB output fix in all bgm firmwares: verification (2026-12-12)

**Question.** The firmware hang of journals [27](../../docs/history/27_FIRMWARE_HANG_PLAN.md)/28 turned out to be a USB effect: when the board's output burst ends with
a full 64-byte packet (result lines of 628, 756 or 884 bytes), the closing zero-length packet never reaches the host,
the last 64 bytes — ending with the board's "ready" line — stay stuck in the host's buffer, and the iCEFARM worker
waits forever. Does the fix (`TX_SAFE`: every line its own USB burst, no burst ending on a full packet) remove the hang
in **every** bgm firmware, without changing anything else they do?

**Setup.** Board I (pico2-ice, analog-wired), iCEFARM worker images `…-diag1-tone4` and `…-diag1-tone4-txsafe`
(raw-line log on). Firmwares: **tone4** (`tone` state; = tone3 + fix), **stream3** (`stream` state; = stream2 + fix),
**pulse_count_v2 s3f** (`pulsecount_v2` state; = s3e + fix). The hang test is [`tools/hardware_checks/zlp_check.py`](../../tools/hardware_checks/zlp_check.py): a constant-0 FPGA
design, with the stimulus chosen so that each result line has an exact length; the upload *after* a 628/756/884-byte
line shows whether the output stalled. Controls: lengths that never hung (565, 692, 757).

## Result
![Hang rate before and after the fix](hang_rate_before_after.png)

| Firmware | Before the fix (uploads after a critical line that hung) | After the fix |
|---|---|---|
| `tone` state: tone3 → **tone4** | 8 / 8 ([journal 28](../../docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md)) | **0 / 46** (tone4s 26 + tone4 14 + tone4 in the final image 6) |
| `stream` state: stream2 → **stream3** | 4 / 4 (`lengths_stream2_unfixed`) | **0 / 15** (`lengths_stream3`) |
| `pulsecount_v2` state: s3e → **s3f** | cannot occur (result ≤ 320 bytes is sent alone; the last burst is always a short status line) | — (fix is defensive) |

Nothing else changed (all on board I, health check after every step, all passed; H1–H11 are the hardware test
stages of [`tests/hw/README.md`](../../tests/hw/README.md)):

| Check | Firmware | Result |
|---|---|---|
| H4 — Thompson wire / constants through the tone state, dithered (gpout) tone | tone4s, tone4 | pass |
| H4 with the PWM tone source | tone4s | pass (duty 0.50 / 1.00 / 0.00) |
| H11 — tone-analog task through the runner, 2 generations | tone4s | pass |
| ADC1 readout (pin 27 high / low / tone) | tone4s | 3300 / 4 / 1652 mV (as before) |
| VarMax smoke (ADC1 variance) | tone4s | as before (ring oscillator ~121, constants ~0) |
| Pulse-count path vs. the tone3 reference of 2026-12-09 ([`pulsecount_check_tone4s.json`](pulsecount_check_tone4s.json)) | tone4s | same to within one counted edge per window |
| 600-evaluation replay of the original hang protocol | tone4s | 0 hangs (tone3: 4) — [journal 28](../../docs/history/28_FIRMWARE_HANG_ROOT_CAUSE.md) |
| H1–H3 — stream output = model bit for bit (3 modes) | stream3 | 5 / 5 pass |
| H6 — multi-output probe (`outs=`) | stream3 | pass |
| H7 — all reference circuits + the evolved seq-detect 1101 genome | stream3 | 12 / 12 pass |
| Route B — 10 channels, 1 s and 100 ms windows | s3f | 30 / 30 channel checks pass |

Build checks: two clean rebuilds of `tone4_t1d`, `stream3_t1` and `pulse_count_v2_s3f` byte-identical; host tests pass
(parser and interlock files unchanged); the changed pulse_count_v2 source without the fix rebuilds the deployed s3e
except the 5-byte build date.

**Conclusion.** The fix removes the hang in both firmwares where it could occur and changes nothing else that the
regression stages measure. All three fixed firmwares are now deployed (image `…-diag1-tone4-txsafe`, the default in
[`lab/yatima/icefarm_up.sh`](../../lab/yatima/icefarm_up.sh)). Details: [journal 29](../../docs/history/29_USB_FIX_ALL_FIRMWARES.md); reports for the
upstream projects: [iCEFARM](../../docs/reports/icefarm-worker-hang.md), [TinyUSB](../../docs/reports/tinyusb-cdc-zlp.md).

## Files
| File | What |
|---|---|
| [`hang_rate_before_after.png`](hang_rate_before_after.png), [`make_figure.py`](make_figure.py) | the figure above and the script that draws it |
| [`lengths_stream2_unfixed.events.jsonl`](lengths_stream2_unfixed.events.jsonl) | exact-length test of the unfixed stream2 (4 hangs) |
| [`lengths_stream3.events.jsonl`](lengths_stream3.events.jsonl) | the same with stream3 (0 hangs) |
| [`lengths_tone4.events.jsonl`](lengths_tone4.events.jsonl), [`lengths_tone4_txsafe_image.events.jsonl`](lengths_tone4_txsafe_image.events.jsonl) | exact-length tests of tone4 (tone4 image; final image) |
| [`tone_regression_tone4s.log`](tone_regression_tone4s.log) | tone regression R1–R6 (R2 re-run separately: pass) |
| [`pulsecount_check_tone4s.json`](pulsecount_check_tone4s.json) | pulse-count path check with tone4s (compare [`runs/pulsecount_check/check.json`](../../runs/pulsecount_check/check.json), tone3) |
| [`verify_txsafe.log`](verify_txsafe.log) | stream3 / s3f / tone4 checks on the final image (route B re-run separately after a reservation race: pass) |
