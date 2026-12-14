# Pin map: every signal path between the RP2350 and the iCE40 (pico2-ice Rev2)

**What this page is.** The complete list of ways a signal can pass between the board's microcontroller (RP2350B) and
its FPGA (iCE40UP5K), the theoretical limits that follow, a wiring plan to reach them on the boards in yatima's hub,
and what each new use would need in software and firmware (WORKLOG item 13). Planning only: no hardware is changed by
this page.

**Where the facts come from.** `tools/analysis/pin_map.py` reads tinyVision's KiCad files of the board (Rev2:
`pico2-ice.kicad_pcb` for which pads share a net, `pico2-ice.kicad_sch` for the RP2350 pin names) and follows every
FPGA pin's net to everything it touches; the result is [`pin_map.json`](pin_map.json). The ten directly wired pins
agree with the hardware measurement of journal 03 (IO template and span routing, 2026-11-26), and the header pads
with [analog-wiring.md](analog-wiring.md). Uncertain points are marked **check**.

## Summary
| | Count | Notes |
|---|---|---|
| FPGA user pins wired to an RP2350 GPIO on the board | **10** | pins 9, 11, 18, 19, 20, 21, 23, 25, 26, 27 — any mix of inputs and outputs, one direction each |
| FPGA user pins that reach only the J2 header | **18** clean (+ 6 shared with an LED, the button or the flash) | free for wiring; not connected to the RP2350 |
| RP2350 GPIOs free on the headers | **17** | 8 PMOD pins (GPIO 32–39), I²C pins (GPIO 2, 3), 7 ADC-capable pins (GPIO 41–47) |
| RP2350 GPIOs free on connector J6 | **10** | GPIO 10–19 on a 22-pin flat-cable connector (needs a breakout) |
| Analog inputs usable for FPGA outputs | **7** | ADC1–ADC7 (GPIO 41–47), each needs one header link; ADC0 is the FPGA's CDONE |
| **Theoretical maximum of RP2350 ↔ FPGA digital lines** | **28** (10 wired + 18 linked) | limited by the FPGA's free pins; up to 34 if the LED, button and flash pins are repurposed |

![Both 2×20 headers of the pico2-ice, J2 and J3, pad by pad. J3 pads 5 to 12 are FPGA pins wired to RP2350 GPIOs (blue), with pad 10, FPGA pin 26, in dark red because the RP2350 drives it; pads 1 to 4 are configuration (purple); pads 17 to 30 and 37 to 40 are RP2350 GPIOs and ADC inputs not wired to the FPGA (green), except the LED pins 18, 20, 22 (yellow). J2 pads 9 to 17, 20 and 27 to 34 are FPGA pins that reach only the header (orange); J2-18 is the clock pin 35 (dark red); J2-19 and J2-22 are wired FPGA pins (blue); the rest is power, ground and configuration](../figures/pico2ice_pin_map.png)

*How to read it:* each box is one header pad, numbered as on the board's schematic (pad 1 at the top, odd pads on the
left). The text says what the pad connects to (`FPGA 27 · GP20` = FPGA pin 27, wired to RP2350 GPIO 20). A link for
new wiring always joins an **orange** pad (free FPGA pin, J2) to a **green** one (free RP2350 GPIO or ADC input,
J3) — never a dark-red, purple or grey one. Drawn by `tools/analysis/pin_map.py --figure` from the Rev2 board file.

## A — FPGA pins wired to the RP2350 on the board
| FPGA pin | RP2350 GPIO | Header pad | Used today | Notes |
|---|---|---|---|---|
| 27 | 20 | J3-9 | **the output** of every single-output design | also J6-17 |
| 26 | 24 | J3-10 | **the input** (tone / stimulus), driven by the RP2350 | **no series resistor**: an FPGA design must never drive it (firmware interlock) |
| 25 | 30 | J3-5 | multi-output stream, edge counter | |
| 23 | 25 | J3-6 | multi-output stream, edge counter | |
| 21 | 26 | J3-11 | multi-output stream, edge counter | |
| 20 | 22 (through R34) | J3-12 | multi-output stream, edge counter | the only one with a series resistor; FPGA global-buffer pin (G3) |
| 19 | 23 | J3-7 | multi-output stream, edge counter | also J6-18 |
| 18 | 27 | J3-8 | multi-output stream, edge counter | |
| 11 | 29 | J2-19 | multi-output stream, edge counter | |
| 9 | 28 | J2-22 | multi-output stream, edge counter | |
| 35 | 21 (through R6) | J2-18 | **the clock**, driven by the RP2350 | never an FPGA output |
| 14, 15, 16, 17 | 7, 6 (R9), 5, 4 | J3-2, J3-4, J3-1, J3-3 | configuration (SPI) | shared with the flash chip; not for user signals |
| 8 (CRESET) | 31 | J2-2 | FPGA reset | not for user signals |
| 7 (CDONE) | 40 (ADC0) via SJ3 | J3-17 | "configured" signal | not for user signals |

So **10 user lines exist without any wiring.** Today one is an input (26) and up to nine are outputs (the
clocked-digital-stream firmware samples GPIO 20–30 in one PIO instruction; the edge-counter firmware counts all ten).

## B — FPGA pins that reach only the headers
| FPGA pin | Header pad | | FPGA pin | Header pad |
|---|---|---|---|---|
| 2 | J2-32 | | 36 | J2-13 |
| 3 | J2-33 | | 37 | J2-17 |
| 4 | J2-34 | | 38 | J2-14 |
| 6 | J2-20 | | 42 | J2-15 |
| 28 | J2-9 | | 43 | J2-16 |
| 31 | J2-10 | | 44 (global buffer G6) | J2-31 |
| 32 | J2-11 | | 45 | J2-30 |
| 34 | J2-12 | | 46 | J2-29 |
| | | | 47, 48 | J2-28, J2-27 |

**Shared, usable with care:** pins 39/40/41 (J3-20/22/18) also drive the RGB LED (D4); pin 10 (J2-21) has the user
button SW2 and a pull-up; pins 12/13 (J2-1/3) are the flash's IO2/IO3 lines. All of J2 is unfitted on a stock board.
**check:** which of these pins sit in IO tiles that bgm's templates can route to (journal 03 routed the 10 shared pins
from every logic cell; the other pins need the same check).

## C — RP2350 GPIOs not wired to the FPGA
| RP2350 GPIO | Where it goes | Use |
|---|---|---|
| 32–39 | J3-23…30 ("PICO PMOD" A1–A4, B1–B4) | 8 free GPIOs, contiguous — good for one PIO program |
| 2, 3 | J2-35, J2-37 (also J6-21/20) | I²C pins with pull-ups (R13, R23): free if no I²C device is used |
| 41–46 | ADC1–ADC6 on J3-19, 21, 37–40 | analog inputs (or digital GPIOs); ADC2 shares the BOOT button network, ADC5/6 have unfitted options |
| 47 | ADC7 via R29 (2.2 kΩ) + diode clamp to J2-39 | protected analog input |
| 10–19 | J6 (22-pin flat-cable connector: "Lane"/"Clock" pairs) | 10 free GPIOs, needs a J6 breakout board **check** connector pitch and orientation |
| 0, 1, 9 | board LEDs | not free |
| 6, 8, 21, 22 | flash SCK path, SRAM select, clock, pin-20 path | not free |

## D — Theoretical limits
**Digital lines.** Every RP2350 ↔ FPGA line carries one direction at a time (one side drives, the other listens).
- **No wiring:** 10 lines. Today: 1 input + 9 outputs is the most the firmware does.
- **With header links:** each free RP2350 GPIO (C) can be wired to a free FPGA pin (B): 18 FPGA pins, 17 GPIOs on the
  headers (+ 10 on J6) → **10 + 18 = 28 lines**, limited by the FPGA side; 34 if the LED, button and flash pins are
  used too.
- Inputs vs outputs: any split of those lines. Every line the RP2350 drives must be added to the safety interlock as a
  pin the FPGA may never drive (today only 26 and 35).

**Analog channels.** 7 (ADC1–ADC7), each an FPGA output pad linked to an ADC pad; a channel also keeps its digital
readout when the FPGA pad is one of the 10 wired pins (analog-wiring.md, layout B). One ADC is shared by all
channels: the RP2350 samples them in turn (about 500 kS/s in total), so 7 channels share that rate.

**Firmware limits (check against the RP2350 datasheet before firmware work).**
- **PIO state machines:** 3 PIO blocks × 4 = 12. Per-pin edge counters use one each (the edge-counter firmware uses
  10, and must leave one for the FPGA loader on pio1); a clocked stream reads or writes many pins with one state
  machine, but only a **contiguous range of GPIOs** per `in pins` / `out pins` instruction.
- **GPIO window:** on the RP2350B each PIO block sees 32 GPIOs from its GPIO base (0 or 16), so one state machine can
  reach GPIO 16–47 or 0–31, not both — the FPGA loader needs pio1 at base 0 (edge-counter firmware notes).
- **Speed:** the clocked stream runs at up to 1 MHz today (one PIO loop per FPGA cycle); sampling more pins per cycle
  costs nothing extra, driving more pins needs a wider `out`. Timed measurements are per-pin hardware counters.

## E — Wiring plan for the boards in yatima's hub
**Step 1 — angled male headers on the board, wiring on a removable female plug.** The prototype (photos below, user
2026-12-13): a **2×6 right-angle (90°) male header** soldered into J3-9…J3-20 (the rows labelled 27/26, 21/20, G/G,
3.3/3.3, ~0/R, ~1/G on the silkscreen), its pins bent so they stick out **past the board's long edge, in the board's
plane**; a **2×6 female header** plugs onto them, and the wiring lives on that female "plug" — here one wire from the
row of pin 27 (J3-9) to the row of ADC1 (J3-19): analog channel 1, the raw link board I has.

![The prototype seen from above: a 2×6 right-angle male header in J3, rows 27/26 to ~1/G, with a black 2×6 female plug on its pins beyond the board edge; a grey wire on the plug joins the pin-27 row and the ADC1 row](../figures/pico2ice_angled_header_top.jpg)

![The same header seen along the board edge: the right-angle pins soldered in J3 next to the ICE PMOD and RP PMOD labels, and the 2×6 female header with its sockets facing outward](../figures/pico2ice_angled_header_edge.jpg)

Why this fits the hub: the boards stand upright in one row, parallel like books on a shelf. Pins that leave in the
board's plane point along the board, not towards the neighbouring board, so the boards can stay plugged in; and a
wiring change means swapping the plug, not soldering on the board. The plug's thickness (two pin rows, about 5 mm
above the component side, plus the wire) is the only part facing the neighbour; the gap between boards in the hub is large enough for it (checked by
the user, 2026-12-14).

**Rules for the plugs** (each plug is a small wiring diagram; label it): never connect J3-10 (FPGA pin 26: the
RP2350 drives it with no series resistor) to anything but its own socket; never bridge the 3.3 V rows (J3-15/16) or
GND rows (J3-13/14) to a signal; keep VBUS/VIN (J3-35/36, 5 V) uncovered. Before a plug goes on a board, check it
with a multimeter (continuity only where intended), then run the board health check.

**Growing it:** the 2×6 header reaches channel 1 (J3-9 → J3-19) and channel 7 (J3-11/12 → J3-21 needs one more row).
Channels 2–5 need J3-5…J3-8 and the ADC pads J3-37…J3-40 at the far end of J3, and the extra digital lines need J2 and
the RP PMOD rows J3-23…J3-30. So the full plan is **2×20 right-angle male headers on J3 (and J2)**, with **2×20 female
plugs** carrying each configuration (for example "analog channels 1–7", "8 extra digital inputs").

**Step 2 — links, in order of value:**

| Link set | What it adds | Links per board |
|---|---|---|
| analog channels 1–7 (analog-wiring.md, layout B) | 7 analog readouts of FPGA outputs (tone discrimination with an RC per channel, VarMax on more boards) | 7 |
| PMOD GPIO 32–39 → FPGA pins 2, 3, 4, 6, 28, 31, 32, 34 (**check** routability first) | 8 more digital lines on one contiguous GPIO range: e.g. 8 inputs into the FPGA | 8 |
| GPIO 2, 3 → FPGA pins 36, 37 | 2 more lines | 2 |
| J6 breakout GPIO 10–19 → FPGA pins 38, 42–48 | 8 more lines (needs the J6 breakout) | 8 |

**Parts (per board):** 1–2 right-angle 2×20 0.1" (2.54 mm) male headers, through-hole (J3; J2 for the extra digital
lines) — or 2×6 pieces as in the prototype for channel 1 only; per wiring configuration one 2×20 (or 2×6) 0.1" female
header as the plug, hook-up wire (26–30 AWG) on its back, and a label; for RC channels the resistors and film
capacitors of analog-wiring.md (they can sit on the plug). Tools as in analog-wiring.md, plus a multimeter for checking
each plug. **check:** exact part numbers, and that the female plug's height clears the neighbouring board.

## F — What each use would need (follow-on items, not built here)
1. **Several circuits on one board, each with its own inputs and outputs (parallel evolution).**
   bgm: a mode that places K copies of a fabric in separate regions of the chip, each routed to its own input and
   output pins (the routing and templates already handle any of the 10 wired pins); the backend sends K genomes'
   circuits in one bitstream and splits the results per genome; the runner evaluates K genomes per upload.
   Firmware: per-pin stimuli and per-pin measurements (the edge counter already counts 10 pins in parallel; the stream
   firmware would drive several input pins per cycle). Safety: the interlock allows exactly the pins in use.
   Example with no wiring: up to 5 circuits with 1 input + 1 output each, or 9 input-free oscillators.
2. **Several outputs from one circuit.** Firmware: already there for the stream (up to 9 outputs, `outs=`) and the
   edge counter. bgm: modes with several output nodes (one pin gene per output) and tasks that score vectors.
3. **Several inputs into one circuit.** Firmware: drive several pins per clock cycle (a wider `out pins`) or several
   tones; the interlock must forbid the FPGA from driving every pin the RP2350 drives. bgm: modes with several clamped
   input nodes; tasks with multi-bit stimuli.
4. **Combinations** of the three: a general "pin plan" in the config (which pins are inputs and outputs of which
   circuit), shared by the mode, the interlock, the backend and the firmware header.

Related: [analog-wiring.md](analog-wiring.md) (the analog channels in detail), [operations](../guide/operations.md)
(safety rules: every pin the RP2350 drives must never be an FPGA output), journal 03 (the measured map of the ten wired
pins), journal 05 (the edge-counter firmware's PIO layouts).
