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
**Step 1 — headers that let boards stay plugged in.** J2 and J3 are unfitted. Proposed: solder **right-angle
(90°) 2×20 male headers** on J2 and J3, pins pointing outward from the board's long edges, so wires leave sideways
and the boards can stay in the hub; links are female–female jumper leads (or a small patch board with right-angle
female sockets). Alternatives: straight headers (taller), or the solderless pogo clips of analog-wiring.md.
**check with the user:** the boards' spacing and orientation in the hub (do sideways pins collide with a neighbour?),
and whether "angled male to female" means right-angle male pins on the board plus female leads, or right-angle
stacking headers (female socket on top, long male pins through the board).

**Step 2 — links, in order of value:**

| Link set | What it adds | Links per board |
|---|---|---|
| analog channels 1–7 (analog-wiring.md, layout B) | 7 analog readouts of FPGA outputs (tone discrimination with an RC per channel, VarMax on more boards) | 7 |
| PMOD GPIO 32–39 → FPGA pins 2, 3, 4, 6, 28, 31, 32, 34 (**check** routability first) | 8 more digital lines on one contiguous GPIO range: e.g. 8 inputs into the FPGA | 8 |
| GPIO 2, 3 → FPGA pins 36, 37 | 2 more lines | 2 |
| J6 breakout GPIO 10–19 → FPGA pins 38, 42–48 | 8 more lines (needs the J6 breakout) | 8 |

**Parts (per board, first two link sets):** 2 × right-angle 2×20 0.1" male headers; about 20 female–female jumper
leads (10–15 cm) or a patch board; for RC channels the resistors and film capacitors listed in analog-wiring.md;
labels. Tools as in analog-wiring.md. **check:** exact part numbers once the header style is chosen.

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
