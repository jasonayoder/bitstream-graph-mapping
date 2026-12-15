# 31 Patch uploads, block-RAM writes and the RP2350-only loop (2026-12-14 … 15)

WORKLOG item 15: how fast can selected parts of the FPGA's block RAM (BRAM) be changed between evaluations, and can
the evaluation loop run on the board's RP2350 with the PC used only now and then? Details, tables and the design note:
[`timing/bram/README.md`](../../timing/bram/README.md).

## What was found
- **BRAM sits at fixed bytes** of every UP5K bitstream (88,646–104,081: 30 blocks × 512 bytes in 8 runs, the same
  command bytes around them in every design); the bitstream's checksum is CRC-16-CCITT over bytes 12–104,084. So BRAM
  can be changed by a plain byte edit (`bgm.chip.bram`).
- **The iCE40 cannot be partly reconfigured**: any change, BRAM included, costs a full reprogram — measured at 23.6 ms
  whatever the content.
- **Patch uploads** (firmware `firmware/common/patch.h`): the board keeps a verified *base*; the PC sends only the
  bytes in which a circuit differs from it (≈ 1 kB instead of 104 kB) and the board rebuilds exactly the bytes the PC
  verified (CRC-32) and runs its interlock again. Per circuit on one board: digital (4,096 cycles) **0.231 → 0.061 s**;
  analog with 2 ms windows **0.219 → 0.049 s**, with 1.1 s windows 1.314 → 1.151 s.
- **The RP2350 alone** changes BRAM and reprograms in **24.9 ms** (29.4 ms with a 4,096-cycle digital evaluation).
- **Run-time BRAM writes** with a loader design that uses only the stream pins (clock 35, data 26, output 27):
  3,000/3,000 words correct at 125 kHz … 1 MHz; **33 µs per word** at 1 MHz, 5× the lab's UART memory controller.
- **Block-RAM contents joined the safety mask** (version 2): only after IceStorm confirms the bytes in the template's own
  base; RAM tile configuration bits stay forbidden; all masks rebuilt and validated.
- **Parallel compiling** in the backends' worker processes: 36.8 → 9.9 ms per circuit (4 processes).
- **A USB receive hang** (2026-12-15): the boards receive in 512-byte USB transfers, which end early only on a short
  packet. An upload whose length is a multiple of 64 bytes but not of 512 left its last bytes in the board's buffer;
  the firmware timed out and the worker re-flashed the board, again and again (an analog patch of 1,280 bytes). It is
  the receive-side twin of the hang of journal 28 and could also hit full uploads whose header has an unlucky length.
  Fix in bgm (`usb_payload`): such an upload gets one space before its header's newline; all parsers skip spaces.

## Safety
Every new firmware build first passed the interlock test S8 on its disarmed twin (bad full bitstreams and patches for
pins 26/35 refused, wrong base/result CRCs and bad parameters refused, good ones accepted): clocked-digital-stream v4
16/16 (twice), timed-analog-measurement v5 14/14. Health checks passed after every hardware step.

## Decisions (the user)
- 2026-12-14: go-ahead for the measurements, the safety-mask change and the run-time loader.
- 2026-12-15: clocked-digital-stream v4 in production (patch uploads the default for digital runs), a patch option for
  analog runs (v5, state `timed-analog-measurement-patch`), parallel compiling; **not pursued** — a faster stream clock
  and hardware CRCs on the RP2350 — for the increased complexity at a marginal performance increase.

## Production check
bgm's own backend, 48 random circuits on a delay-line stimulus, patches and full uploads: 44/48 equal to the simulator
bit for bit both ways; the other 4 give a different output on every run with either upload (oscillating circuits),
so patches reproduce full uploads exactly. Worker image `bmc/icefarm:bgm-v4-1` (`lab/yatima/icefarm/icefarm_v4/`).
