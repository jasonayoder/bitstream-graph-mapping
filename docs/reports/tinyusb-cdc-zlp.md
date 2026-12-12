# Report for TinyUSB: CDC bulk-IN burst ending in a full packet — the last 64 bytes never reach the Linux host

*Prepared 2026-12-12 by the bitstream-graph-mapping (bgm) project, for the TinyUSB maintainers
(github.com/hathach/tinyusb). Status: **observed and reproducible from the host side; the device-side cause is not
localised.** Please check the issue tracker for an existing report before filing (we have not done so yet).*

## Environment
| | |
|---|---|
| Device | pico2-ice (RP2350B, QFN-80) — full-speed USB device, CDC ACM ×2 + DFU (pico-ice-sdk `ice_usb`) |
| TinyUSB | as bundled with pico-sdk 2.1.1: `lib/tinyusb` commit 86ad6e56c (2024-12-25), version string 0.18.0 |
| SDK / toolchain | pico-sdk 2.1.1, pico-ice-sdk e5f71da (2025-10-05), arm-none-eabi-gcc 13.2.1 |
| `tusb_config.h` | `CFG_TUD_CDC 2`, `CFG_TUD_CDC_RX_BUFSIZE 512`, `CFG_TUD_CDC_TX_BUFSIZE 512`, `CFG_TUD_CDC_EP_BUFSIZE 512` |
| Host | Ubuntu 22.04, Linux 5.15.0, EHCI (`ehci-pci`) → Intel rate-matching hub → 3 cascaded Realtek RTS5411 USB 2.0 hubs → device (12 Mbit/s) |
| Host software | pyserial 3.x on `/dev/ttyACM*` (Linux `cdc-acm`), port opened with DTR set |
| Firmware loop | bare-metal superloop calling `tud_task()`; no RTOS; `pico_stdio_usb` linked but its background IRQ task is not active (LIB_TINYUSB_DEVICE) |

## What happens
The firmware writes a result line of L bytes and, within microseconds, four short status lines (76 bytes total):
```c
// result: blocking loop until everything is queued
while (len) { n = tud_cdc_n_write(0, s, len); s += n; len -= n; tud_cdc_n_write_flush(0); tud_task(); }
// then, non-blocking, each followed by tud_cdc_n_write_flush(0), with tud_task() between them (main loop):
"IDLE\r\n"  "USB Connected :)\r\n"  "USB Reconnected :)\r\n"  "Waiting for bitstream transfer\r\n"
```
For **L = 628, 756 or 884** (L ≡ 116 mod 128, 512 < L ≤ 1024) the host receives exactly L + 12 bytes — up to and
including `USB Co` — and **the remaining 64 bytes never arrive** (the device then waits for host input, so nothing else is
sent). `in_waiting` stays 0 for minutes. Every such case hung (8/8); 561 bursts with other lengths were all complete,
including L ≡ 52 mod 128 (692, 820), whose tail is also a whole number of 64-byte packets.

## Our reading
1. TinyUSB sends the first 512 bytes as one transfer (FIFO → endpoint buffer); the remaining L − 512 + 76 bytes form a
   second transfer — for L ≡ 52 mod 64 a whole number of **full** 64-byte packets (5 packets for L = 756).
2. `cdcd_xfer_cb()` (class/cdc/cdc_device.c) should then queue a zero-length packet:
   ```c
   if (0 == tud_cdc_n_write_flush(itf)) {
     if (!tu_fifo_count(&p_cdc->tx_ff) && xferred_bytes && (0 == (xferred_bytes & (BULK_PACKET_SIZE - 1)))) {
       if (usbd_edpt_claim(rhport, p_cdc->ep_in)) usbd_edpt_xfer(rhport, p_cdc->ep_in, NULL, 0);
     }
   }
   ```
3. Linux `cdc-acm` reads into 128-byte URBs (2 × wMaxPacketSize) and completes a URB only when it is full or a short /
   zero-length packet arrives. Everything up to byte L + 12 (a multiple of 128) is delivered; the last 64 bytes sit in
   a half-filled URB. **This matches a zero-length packet that never arrives at the host** — either not queued, not
   sent by the RP2350 port, or lost between the hubs. For L ≡ 52 mod 128 the burst ends exactly on a URB boundary, so a
   missing zero-length packet is invisible — which matches the controls.
4. What we cannot tell from the host: whether the ZLP branch above executes (e.g. the FIFO not empty at the callback,
   or the claim failing), whether `dcd_edpt_xfer(…, NULL, 0)` arms the endpoint correctly on the RP2350 after a
   multi-packet transfer, or whether the hub chain drops it. A USB analyser trace, or a device-side counter around the
   ZLP branch, would settle it.

## Reproduction
Firmware: any TinyUSB CDC device with the configuration above that, on request, writes a line of a chosen length L
with the blocking loop and then the 76 bytes of status lines as shown. Host: read the port with pyserial; send a
request for L = 756; expect L + 76 bytes; observe L + 12. Our hardware reproduction uses the bgm length test
(`tools/hardware_checks/zlp_check.py`, constant-0 FPGA design; result line length set by the stimulus).

## Workaround (verified)
Never let a burst end on a full packet: write every line as its own burst (wait until the TX FIFO is empty and the IN
endpoint idle) and pad lines whose length is a multiple of 64 by one byte. 0 hangs in 61 critical bursts (two
firmwares) and in 600 mixed evaluations; unfixed, every critical burst hung (12/12). Code: bgm
`firmware/timed-analog-measurement/main.cpp` (`TX_SAFE`), `firmware/clocked-digital-stream/main.cpp` (`cdc_line`).

## What would help us
- Confirmation whether a full-packet transfer followed by an empty FIFO is expected to produce a ZLP on the RP2040/RP2350
  port in this version, and whether a fix exists in a later release.
- If useful, we can run an instrumented firmware (counters around the ZLP branch, endpoint state after the transfer)
  and report back.
