# Reports for outside projects

Write-ups meant to be shared with the maintainers of software we depend on: what we observed, how to reproduce it, and
what change we propose. Each report is self-contained (a reader does not need to know bgm); the bgm journal entries
hold the full evidence.

| File | For | What it says |
|---|---|---|
| [`icefarm-worker-hang.md`](icefarm-worker-hang.md) | iCEFARM (evolvablehardware/iCEFARM) | The worker waits forever when a board's ready line is held back; proposed worker timeouts and a firmware-template fix; smaller issues found along the way |
| [`tinyusb-cdc-zlp.md`](tinyusb-cdc-zlp.md) | TinyUSB (hathach/tinyusb) | A CDC burst that ends in a full 64-byte packet loses its last 64 bytes on a Linux host (the zero-length packet never arrives); environment, reproduction, workaround |

Background: the firmware hang investigation, journals [27](../history/27_FIRMWARE_HANG_PLAN.md) (evidence and plan),
[28](../history/28_FIRMWARE_HANG_ROOT_CAUSE.md) (cause and fix) and [29](../history/29_USB_FIX_ALL_FIRMWARES.md) (the fix in all bgm firmwares).
