# edge-counter-10ch — version history (formerly pulse_count_v2)

Developed 2026-11-25…27 as a staged replacement for iCEFARM's `pulse_count` firmware ("Option C"), every stage a
separate build variant so each change could be tried on hardware alone. Only the latest variant is built now; the
switches for the others are still in `main.cpp` (2026-12-12, WORKLOG item 2).

| Variant(s) | What it tried / added |
|---|---|
| s0 | original measurement code + the remote-recovery safety net (watchdog → USB bootloader) |
| s1, s1w | hardware-timed 1 s window (counter started, hardware alarm stops it); `W<us>` window header |
| s2, s2a, s2b, s2c, s2x, s2cr1–9 | counting several GPIOs in the same window; PIO layouts that do not disturb the FPGA loader (s2x: negative control) |
| s2d, s2dr1–9 | layout 2 = the measured pin map (GPIO 20, 22–30) |
| s3, s3d | window header + layout 2 |
| s3e | one-shot window header (deployed 2026-11-26 … 2026-12-12) |
| **s3f** | s3e + the USB output fix (journal 29). Deployed; built as `edge_counter_10ch`. |

Renamed to `edge-counter-10ch` on 2026-12-12; the s3f code is unchanged by the rename (identical function list and
sizes).
