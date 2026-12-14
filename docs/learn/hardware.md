# Hardware basics: the board, the FPGA and its pins

**In one sentence.** Each experiment runs on a *pico2-ice* board: a small FPGA (the iCE40UP5K, where the evolved
circuit lives) next to a microcontroller (the RP2350, which loads the circuit, feeds it input and measures its output).

## The idea
An **FPGA** (field-programmable gate array) is a chip whose logic and wiring are set by a file, the **bitstream**,
loaded at power-up or whenever we like. Change the bitstream and the chip becomes a different circuit — in a fraction
of a second, as often as we want. That is what makes it a good place for evolution: every genome becomes a real
circuit on real silicon.

The **pico2-ice** board (by tinyVision) carries two chips:

- **iCE40UP5K** (Lattice) — the FPGA: 5,280 logic cells. Its bitstream format was decoded by the open-source
  *Project IceStorm*, which is why bgm can write bitstreams directly, bit by bit, without the vendor's tools.
- **RP2350B** (Raspberry Pi) — a microcontroller with two processor cores and small programmable I/O engines (*PIO*)
  that can drive and read pins with exact timing. Our **firmware** on it is the lab instrument: it loads the
  bitstream, plays the stimulus into the FPGA, clocks it, and measures the output.

Nine of these boards (A–I) sit in a USB hub on the lab computer *yatima*, served by **iCEFARM**, a program that hands
boards out to experiments and flashes the right firmware onto them. bgm never talks to a board directly.

## What the chip looks like inside
![Floorplan of the iCE40UP5K: a grid of 660 blue logic tiles in 22 columns and 30 rows, split into three islands by two orange RAM columns at x = 6 and x = 19; green IO tiles along the top and bottom edge; purple multiplier (DSP) tiles on the left and right edge; a black square marks the standard 8×8 grid near the top centre; arrows mark the IO tiles of pins 26 and 27 and of pin 35, the clock](figures/chip_floorplan.png)

*How to read it:* each square is a **tile** at its (x, y) position, drawn from IceStorm's chip database as bgm loads
it. **Blue** tiles are logic tiles (8 logic cells each — this is where evolved circuits live). The two **orange**
columns are memory (RAM) tiles; they split the logic into three *islands* (5, 12 and 5 columns wide), and a circuit
that crosses them needs long wires. **Green** tiles along the top and bottom are the pins (IO); **purple** tiles at
the sides are 8 hardware multipliers (DSP blocks, 4 tiles each), which bgm does not use. The black square is
`fabric8`, the 8×8 grid of the standard experiments, placed next to the pins it uses.

## The pins that matter
Of the FPGA's 48 package pins, three carry every standard experiment:

| FPGA pin | Role | Driven by |
|---|---|---|
| 26 | the **input** of the evolved circuit (stimulus, tone) | the RP2350 |
| 27 | the **output** the RP2350 measures | the FPGA (the evolved circuit) |
| 35 | the **clock** (only when the experiment is clocked) | the RP2350 |

Pins 26 and 35 are driven by the RP2350, so an FPGA design must **never** drive them too: two outputs fighting on one
wire can damage the board. Every bitstream is checked for this twice, on the PC and in the firmware
([measurement path](measurement.md), [safety rules](../guide/operations.md)). Eight more FPGA pins are wired to the
RP2350 and used by the multi-output firmwares; the full list, and what more could be wired, is in the
[pin map](../reference/pin-map.md).

## A worked example: how long the circuit itself runs
How long a circuit is *measured* depends on the kind of task, and is fixed by the experiment's settings:

- **Digital (clocked stream):** the 4,096-cycle training stimulus of a sequence-detector run lasts 4,096 cycles at
  1 MHz, about **4 ms**.
- **Analog (free-running oscillator):** the oscillator map measured each circuit's frequency in 5 windows of 200 ms,
  **1 s** of measuring per circuit — 250 times longer.

Around the measurement come compiling the genome, checking the bitstream, sending it over USB, configuring the FPGA
and returning the result. How long each of those stages takes has not been timed yet; a timing study is planned
(WORKLOG item 14), and this page will show its timeline.

## Where it appears in bgm
- The boards, by letter: [`lab/yatima/boards.yaml`](../../lab/yatima/README.md); configs name boards by letter, never
  by serial number.
- The chip as bgm sees it (tiles, wires, pins): [`src/bgm/chip/`](../../src/bgm/chip/README.md).
- The firmwares on the RP2350: [`firmware/`](../../firmware/README.md); the backend that talks to iCEFARM:
  [`src/bgm/backends/`](../../src/bgm/backends/README.md).

## Further reading
- Journals [01 — iCE40 bitstream and tiles](../history/01_ICE40_BITSTREAM_AND_TILES.md),
  [03 — span routing and IO](../history/03_SPAN_ROUTING_AND_IO.md) (pins checked on real boards) and
  [04 — hardware and iCEFARM](../history/04_HARDWARE_AND_ICEFARM.md).
- Project IceStorm (C. Wolf, M. Lasser): the reverse-engineered iCE40 bitstream documentation bgm builds on.
- Lattice Semiconductor, *iCE40 UltraPlus Family Data Sheet*; Raspberry Pi Ltd, *RP2350 Datasheet*.
