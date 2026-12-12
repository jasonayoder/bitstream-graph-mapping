# Report for iCEFARM: worker waits forever when a board's ready line is held back (and other findings)

*Prepared 2026-12-12 by the bitstream-graph-mapping (bgm) project for the iCEFARM maintainers
(github.com/evolvablehardware/iCEFARM). Based on iCEFARM 0.1.16 (commit 3069253, 2026-09-21) running on a local
worker with 9 pico2-ice boards (RP2350B + iCE40UP5K). Full evidence: bgm journal 28/29 and
`results/2026-12-11_hang_rootcause/`. A separate report covers the TinyUSB side
([tinyusb-cdc-zlp.md](tinyusb-cdc-zlp.md)).*

## Summary
1. **A firmware/USB effect can withhold the board's `Waiting for bitstream transfer` line, and the worker then waits
   forever.** `Reader.waitUntilReady()` and `Reader.waitUntilPulse()` (in `UploadState.py`) have no timeout, so one
   lost line leaves the device stuck in `flashing_default`; only a worker restart recovers it. We propose timeouts that
   take the existing `reboot()` path (patch below).
2. **The cause in our case:** when a board writes a burst whose last USB transfer is a whole number of full 64-byte
   packets, the closing zero-length packet does not reach the host; Linux `cdc-acm` then holds the last 64 bytes in a
   half-full read buffer. Our tone/stream firmwares are derived from iCEFARM's `firmware/pulse_count` template: after a
   result line of 628, 756 or 884 bytes (any L ≡ 116 mod 128 between 513 and 1024), the trailing status lines
   (`IDLE`, `USB Connected :)`, `USB Reconnected :)`, `Waiting for bitstream transfer`, 76 bytes) end in exactly that
   way — **every** such upload hung (8/8), no other length ever did (0/561).
3. **iCEFARM's own firmwares:** `pulse_count` cannot hit the condition (its result is ~90 bytes, sent as one short
   transfer). `variance` writes 500 samples (≈2–2.5 kB) with **non-blocking** `tud_cdc_n_write_str` into a 512-byte TX
   FIFO, so it can silently drop data, and its bursts can end on full packets; in our lab the `variance` state once hung
   after one bitstream and left the board stuck (2026-11-27) — plausibly the same mechanism, not verified.
4. **A firmware-side fix** that never relies on a zero-length packet (verified on hardware in two firmwares: 0 hangs
   in 61 critical uploads and in 600 mixed evaluations, where the unfixed firmwares hung on every critical upload, 12/12) — suggested for the
   template so derived firmwares inherit it.
5. Other issues found while using iCEFARM (smaller; details at the end): `ControlDatabase.extend` returns only the
   first row; RP2040 pico-ice boards plugged into a pico2-ice worker are grabbed and marked broken; the `Reader`'s
   `str(bytes)[2:-1]` decoding is fragile.

## 1. The hang, as the worker sees it
Worker log of a hang (one board): `uploading bitstream <id>` and then nothing — no `waiting for result`. The run thread
is inside `_writeBitstream()` → `self.reader.waitUntilReady()`, waiting for a `Waiting for bitstream transfer` line that
never arrives. The board meanwhile is alive: it services USB (it accepts the 1200-baud reboot request) and feeds its
watchdog, so no exception and no `Watchdog timeout` line ever reaches the worker. The device stays `flashing_default`
after the reservation ends; `docker restart icefarm-worker-1` (re-flashes all boards, ~20 s) is the only remedy.

We confirmed what arrives with an observation-only patch of `UploadState.py` that logs every line and, after 20 s of
waiting, the not-yet-terminated input buffer. Every hang looks like this (board I, 2026-12-11):
```
… line   pulses: 75586 tone: ok n=11 …  [result line, 756 bytes incl. CRLF]
… line   IDLE
… wait_ready  <next bitstream id>
… stall_ready 20s in_waiting=0 reader_alive=True partial='USB Co'
```
The bytes stop after `USB Co` — byte 768 of the burst, a multiple of 128 — and nothing more ever arrives.

## 2. Why the bytes stop (summary; the USB detail is in the TinyUSB report)
- USB full speed sends bulk data in packets of ≤ 64 bytes; a **short** packet (< 64 bytes) tells the host that a
  transfer ended. When a transfer is an exact multiple of 64 bytes, the device must add a **zero-length packet**.
- Linux `cdc-acm` reads into 128-byte buffers and passes data to the tty only when a buffer is full or a short/zero-length
  packet arrives.
- The firmware writes a 756-byte result with a blocking loop, then the four status lines (76 bytes) within
  microseconds. TinyUSB (TX FIFO and endpoint buffer 512 bytes) sends 512 bytes, then the remaining 320 bytes = 5 full
  packets. The last 64 bytes (`nnected :)\r\nUSB Reconnected :)\r\nWaiting for bitstream transfer\r\n`) half-fill a
  128-byte host buffer and wait for a zero-length packet that never arrives.
- Deterministic in the line length: we can trigger it with a constant-0 circuit by choosing stimuli that give a
  628/756/884-byte line (8/8 hangs); lengths 629, 692, 755, 757, 820, 885 never hang.

## 3. Proposed changes to iCEFARM

### 3a. Worker: time out instead of waiting forever (`src/icefarm/worker/device/state/core/UploadState.py`)
The `run()` loop already turns exceptions from `_writeBitstream()` and `waitUntilPulse()` into `self.reboot()`, which
re-flashes the board and re-queues the bitstream. Giving the two waits a timeout uses that path, so a lost line costs
one re-flash instead of a stuck board:
```python
READY_TIMEOUT_S = 10          # the firmware prints the ready line right after the previous result
RESULT_TIMEOUT_S = 120        # longest evaluation + margin; could be per state (tone/stream jobs differ)

class Reader:
    def waitUntilReady(self, timeout=READY_TIMEOUT_S):
        with self.cv:
            if not self.cv.wait_for(lambda: self.ready or self.exiting, timeout=timeout):
                raise TimeoutError("no 'Waiting for bitstream transfer' line")
            self.ready = False

    def waitUntilPulse(self, timeout=RESULT_TIMEOUT_S):
        with self.cv:
            if not self.cv.wait_for(lambda: self.last_result is not None or self.exiting, timeout=timeout):
                raise TimeoutError("no result line")
            last_result = self.last_result
            if last_result is False:
                raise Exception()
            self.last_result = None
            return last_result
```
Please also log the timeout (and the partial input buffer) at warning level — it makes the next problem of this kind
visible immediately. Our observation-only logging patch is available if useful
(`lab/yatima/icefarm/icefarm_diag1/UploadState.py` in the bgm repository).

### 3b. Firmware template: never end a burst on a full packet (`firmware/pulse_count/main.cpp`, `firmware/variance/main.cpp`)
Route every line through one helper that (i) writes the whole line (blocking, feeding the watchdog), (ii) waits until
the TX FIFO is empty and the CDC IN endpoint idle (bounded, 200 ms), and (iii) pads a line whose length is a multiple of
64 with one space before CRLF. Each line is then its own burst and every burst ends with a short packet:
```c
#include "device/usbd_pvt.h"                    // usbd_edpt_busy
static const uint8_t CDC0_EP_IN = 0x82;         // TUD_CDC_DESCRIPTOR(ITF_NUM_CDC0, ..., EPIN+2, 64)

static void cdc_write_n(const char *s, size_t len) {
    while (len) {
        uint32_t n = tud_cdc_n_write(0, s, len);
        s += n; len -= n;
        tud_cdc_n_write_flush(0);
        tud_task();
        watchdog_update();
    }
}
static void cdc_drain(uint32_t timeout_ms) {     // TX FIFO empty and IN endpoint idle (or the host is not reading)
    absolute_time_t deadline = make_timeout_time_ms(timeout_ms);
    while (absolute_time_diff_us(get_absolute_time(), deadline) > 0) {
        tud_cdc_n_write_flush(0);
        tud_task();
        watchdog_update();
        if (tud_cdc_n_write_available(0) == CFG_TUD_CDC_TX_BUFSIZE && !usbd_edpt_busy(0, CDC0_EP_IN)) return;
    }
}
static void cdc_line(const char *s) {            // use for EVERY line, including the status lines
    size_t len = strlen(s);
    cdc_drain(200);
    if (len >= 2 && len % 64 == 0 && s[len - 2] == '\r' && s[len - 1] == '\n') {
        cdc_write_n(s, len - 2);
        cdc_write_n(" \r\n", 3);                 // pad: the burst can no longer end on a full packet
    } else {
        cdc_write_n(s, len);
    }
    cdc_drain(200);
}
```
then replace each `tud_cdc_n_write_str(0, X); tud_cdc_n_write_flush(0);` (and `tud_cdc_write_str("USB Connected …")`)
with `cdc_line(X);`. For `variance`, build the sample line in a buffer (or write it with `cdc_write_n` in chunks) and
end it with `cdc_line("\r\n")` — no more silently dropped samples. Cost: about 1 ms per line; evaluation timing was
unchanged in our measurements.

Verification in bgm (board I, firmware tone4 = our tone firmware + this helper): 0 hangs in 26 uploads that follow a
628/756/884-byte line (unfixed firmware: 1 hang per such upload), 0 hangs in 600 mixed evaluations (unfixed: 4/600);
the same helper in our stream firmware: 0 hangs in 15 critical uploads (unfixed: 4/4). Host tests and two clean rebuilds byte-identical.

## 4. Other issues found (smaller)
- **`ControlDatabase.extend` returns only `data[0]`** (the first row): a multi-serial extension extends every board but
  reports one, so a client cannot confirm which reservations were extended (we now extend board by board). bgm journal 20.
- **RP2040 pico-ice boards on a pico2-ice worker:** the worker accepts the `pico-ice` model name, the flash fails, and the
  board is marked `broken` (2026-12-05). A model check (RP2040 vs RP2350) before flashing would avoid it.
- **`Reader.read()` decodes with `str(data)[2:-1]`** (the Python repr of the bytes) and searches for the literal
  characters `\\r\\n`. It works for plain ASCII but turns quotes, backslashes and non-ASCII bytes into escape
  sequences; splitting the raw bytes on `b"\r\n"` and decoding with `errors="replace"` would be safer.
- **`variance` state:** hung after one bitstream on 2026-11-27 and left the board stuck (see 3b for a likely cause).

## Contact / data
bgm repository: `docs/history/27_FIRMWARE_HANG_PLAN.md`, `28_FIRMWARE_HANG_ROOT_CAUSE.md`, `29_USB_FIX_ALL_FIRMWARES.md` (verification),
`results/2026-12-11_hang_rootcause/` (event logs, raw-log excerpts of all 10 stalls), the length test
`tools/hardware_checks/zlp_check.py`, the firmware fix in `firmware/timed-analog-measurement`, `firmware/clocked-digital-stream`, `firmware/edge-counter-10ch` (s3f).
