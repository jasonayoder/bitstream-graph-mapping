# 29 The USB output fix in all bgm firmwares: tone4, stream3, pulse_count_v2 s3f (2026-12-12)

Follows [28](28_FIRMWARE_HANG_ROOT_CAUSE.md) (the hang was a USB effect: a burst ending on a full 64-byte packet lost
its closing zero-length packet, so the board's ready line stayed in the host's buffer). User request of 2026-12-12:
complete the tone regression checks; promote the fix as **tone4** with its own image tag and default override; apply the
same fix to stream2 and pulse_count_v2; verify every adjusted firmware; write reports for iCEFARM and TinyUSB.
Data, figure and tables: [results/2026-12-12_usb_fix_all_firmwares](../../results/2026-12-12_usb_fix_all_firmwares/README.md).

## What changed
- **tone4** (`firmware/tone4_fw`): the fix (`TX_SAFE`) is now on by default; the deployed build is `tone4_t1d`
  (armed + diagnostic codes, like tone3_t1d). The hang-study builds stay: `x3_t1d` (tone3 behaviour), `b_t1d`, `r_t1d`.
- **stream3** (`firmware/stream3_fw`, `build_stream3.sh`) = stream2 + the same helper: every line (result and status)
  goes through `cdc_line()` — wait until the TX FIFO is empty and the CDC IN endpoint idle, write the line, pad a line
  whose length is a multiple of 64 by one space, wait again. Deployed build `stream3_t1` (the stream2 build in use was
  `stream2_t1`).
- **pulse_count_v2 s3f** (`firmware/pulse_count_v2`, new variant; `build_pulse_count_v2.sh <outdir> s3f`) = s3e + the
  helper behind a `TX_SAFE` switch (default off, so every older variant is unchanged — the changed source rebuilds s3e
  identical to the deployed file except the 5-byte build date). Analysis: its result line (≤ 320 bytes) always goes out
  as a transfer of its own and the burst ends with a short status line, so this firmware cannot hit the hang; the fix
  is defensive. iCEFARM's own `pulse_count` firmware is in the same position; its `variance` firmware is not (see the
  iCEFARM report).
- **Worker images:** `bmc/icefarm:v2-tone5-stream2-tone2-tone3-diag1-tone4` (tone4 as `tone.uf2`;
  [icefarm_tone4](../../lab/yatima/icefarm/icefarm_tone4/APPLY.md)) and, on top,
  `…-diag1-tone4-txsafe` (stream3 and s3f; [icefarm_txsafe](../../lab/yatima/icefarm/icefarm_txsafe/APPLY.md)) — **applied,
  and the default override of `lab/yatima/icefarm_up.sh`**. Both keep the observation-only raw-line log of diag1.
- **Tools:** `tools/zlp_check.py` — the exact-length test for the `tone` and `stream` states (stream: the line length is
  set by the number of stimulus bits, calibrated from the raw log); `firmware/route_b_test.py` now reports a failed
  reservation instead of crashing.

## Verification (board I; health check after every step: all passed)
| Step | Result |
|---|---|
| Tone regression with tone4s (identical code): H4 gpout tone, H4 pwm tone, H11 runner, ADC1 readout, VarMax smoke, pulse-count path vs. the tone3 reference | all pass; pulse-count frequencies equal within one counted edge per window |
| **stream2 baseline** (unfixed, exact lengths) | hang after **4/4** critical lines (628, 756 ×2, 884), controls 565/757 fine — the same bug as tone3 |
| tone4 image: H4; exact lengths 5 rounds | pass; **0/14** critical uploads hung |
| txsafe image, stream3: exact lengths 5 rounds | **0/15** critical uploads hung |
| stream3: H1–H3 (output = model bit for bit), H6 multi-output, H7 reference circuits | 5/5, pass, 12/12 |
| txsafe image, pulse_count_v2 s3f: route B (10 channels, 1 s and 100 ms windows) | 30/30 channel checks |
| txsafe image, tone4: exact lengths 2 rounds | **0/6** |

Altogether, after the fix: 0 hangs in 61 uploads that follow a critical-length line (tone 46, stream 15), where the
unfixed firmwares hung on every one (12/12). Reproducibility: two clean rebuilds of each deployed build byte-identical;
host tests pass.

## Reports for the upstream projects
- [docs/reports/icefarm-worker-hang.md](../reports/icefarm-worker-hang.md) — the worker's unbounded waits (patch with
  timeouts that use the existing reboot path), the firmware-template fix, the `variance` firmware's non-blocking dump,
  and smaller issues (`ControlDatabase.extend`, RP2040 boards, byte decoding).
- [docs/reports/tinyusb-cdc-zlp.md](../reports/tinyusb-cdc-zlp.md) — environment, observation, reading of the ZLP code
  path, what is not yet localised, reproduction, workaround.
Neither has been sent; the user decides.

## Lessons (process)
- Two of my own slips cost time: a `pkill -f` pattern that matched the shell running it (twice), and a warm-up
  evaluation in `zlp_check.py` that only made sense for the stream state. Both fixed; kill by PID from now on.
- The firmware rule "reproducibility check and host tests before a board sees new firmware"
  (docs/guide/operations.md) was applied late for the tone4 builds (after the first hardware tests); done for all
  deployed builds now.
