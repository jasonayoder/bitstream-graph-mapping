# I/O template, output pins and span routing

Code: `pulse_test.py` (template, local output path), `span_route.py` (span router, coverage,
discovery design). Results: `PULSE_OFFLINE.md`, `ROUTING.md`.

## Fixed I/O template (identical in every candidate; `pulse_test.make_template`)
- **Clock**: FPGA pin 35 = IO tile (12,31) io_1. Its tile bits are copied from the arachne seed
  (`build/seed.asc`): IOB_1 PINTYPE_0, IoCtrl IE_0, REN_0, cf_bit_39, D_IN_0 → span4_horz_r_10 →
  local_g1_2 → fabout → glb_netwk_4. These are the same IO bits as iCEFARM's working nextpnr bitstream.
  (Pin 35 could also feed glb_netwk_7 directly via the padin extra bit; not used.)
- **Output**: FPGA pin 27 = IO tile (18,31) io_1: IOB_1 PINTYPE_0/3/4, IoCtrl REN_0, cf_bit_39 (copied
  from iCEFARM's reference bitstream). No `padeb_test` bits; arachne sets them, nextpnr doesn't.
- IO control bits are crossed: io_1 uses REN_0, io_0 uses REN_1 (`ieren_db`). cf_bit_39 is for io_1,
  cf_bit_35 for io_0.
- Every bitstream gets `.comment` (104,090 bytes) and `icebox_colbuf -f`.

## Local output path (no spans)
IO tiles read the LC outputs of the adjacent logic tile (`logic_op_bot_<lc>`, also bnl/bnr). Pin 27
from LC0 of logic tile (18,30): `logic_op_bot_0 → local_g1_0 → io_1/D_OUT_0` (`pulse_test.attach_output`).

## Span router (`span_route.py`)
- Graph of all 103,383 physical nets (`icebox all_group_segments`, 13 s; cached in
  `build/route/routing_graph.pkl`). Every buffer/routing entry is a directed edge.
- An output route may use only edges whose destination is a span wire (sp4/sp12/span4/span12), plus
  the pin's IO-tile local track and `io_z/D_OUT_0`. Nets already driven in the design are forbidden,
  so routes never touch the graph or the template.
- After writing, every touched tile is re-decoded. Any collateral switch → ban that edge and search
  again. Identical-bit aliases are allowed.
- **Coverage**: every one of the 5,280 LCs reaches every RP2350-shared pin (27, 18, 19, 20, 21, 23, 25,
  26, 9, 11) in 2–10 switches (median 7).
- **Hardware**: rings in island 1, island 3, the centre and the far corner, each routed over 7–8 span
  switches to pin 27: 12/12 in band. Batch 2 used span-routed outputs for all 21 graphs: 63/63.
- **Discovery design** (`build/route/manifest_discovery.json`): 10 rings of lengths 16…88 routed
  simultaneously to the 10 pins, with no collisions; each simulates at its own frequency. Needs
  multi-channel firmware to measure.

## Output IO-cell bits for other pins (learned from an arachne design)
Pins 27, 18, 19, 20, 21, 25 (io_1): `IOB_1 PINTYPE_0/3/4, IoCtrl REN_0, cf_bit_39` in the pin's tile.
Pins 23, 26, 9, 11 (io_0): `IOB_0 PINTYPE_0/3/4, IoCtrl REN_1, cf_bit_35`.
Locations (sg48): 27 (18,31,1); 26 (18,31,0); 25 (19,31,1); 23 (19,31,0); 18 (22,0,1); 19 (21,0,1);
20 (19,0,1); 21 (18,0,1); 9 (15,0,0); 11 (17,0,0); 35 clock (12,31,1).

## RP2350 GPIO ↔ FPGA pin map (MEASURED on hardware 2026-11-26)
Measured with the 10-ring discovery design (`build/route/manifest_discovery.json`, every pin a distinct
frequency) and firmware layout 2 (`s2d`/`s2dr<k>`, one channel reported per run via route A), board
C47D0549D1C3DCA2. Each reading matched its ring to within ±0.001 % (ranges over all layout-1 and layout-2
reads of that GPIO; 2-6 reads each).
| RP2350 GPIO | FPGA pin | IO cell | ring | measured /s |
|---|---|---|---|---|
| 20 | 27 | (18,31,1) | 16 | 1,500,001–1,500,009 |
| 27 | 18 | (22,0,1) | 24 | 1,000,002–1,000,006 |
| 23 | 19 | (21,0,1) | 32 | 750,002–750,004 |
| 22 | 20 | (19,0,1) | 40 | 600,001–600,005 |
| 26 | 21 | (18,0,1) | 48 | 500,001–500,002 |
| 25 | 23 | (19,31,0) | 56 | 428,572–428,573 |
| 30 | 25 | (19,31,1) | 64 | 375,000–375,003 |
| 24 | 26 | (18,31,0) | 72 | 333,333–333,336 |
| 28 | 9 | (15,0,0) | 80 | 300,000–300,003 |
| 29 | 11 | (17,0,0) | 88 | 272,727–272,729 |
| 21 → | 35 (clock) | (12,31,1) | – | 48 MHz from clk_usb (SDK `pico2_fpga.pin_clock`) |

Other fixed RP2350 pins (SDK `pico2_fpga`): CRESET 31, CDONE 40, SPI MISO 4 / CS 5 / SCK 6 / MOSI 7.
GPIOs 36, 37, 38 read 0 on all 10 rings: they are not connected to any of these pins (caveat: a
PIO counter on a GPIO ≥ 32 has not been shown to count, so this is not proof).

**Doc error corrected:** this section used to list a "schematic text (Rev2 PDF)" map
(22↔20, 23↔19, 25↔26, 26↔23, 27↔21, 28↔18, 36↔9, 37↔11, 38↔25). That map is **wrong** for 6 of 9 pins.
It was most likely misread from `pdftotext` output, where the schematic's connector-label columns
come out interleaved. The **pinout diagram** (ICE25/RP30, ICE23/RP25, ICE19/RP23, ICE18/RP27, ICE26/RP24,
ICE21/RP26, ICE20/RP22, ICE9/RP28, ICE11/RP29) was right for every pin. Also: the board header's
`ICE_GPOUT_CLOCK_PIN 22` is unused and stale; the FPGA clock really is GPIO 21.
The pico-ice-sdk `pico2_ice.pcf` agrees: FPGA 18-21, 23, 25-27 are the "ICE_RP_PMOD" pins shared with
the RP2350, and 9/11 are the FPGA "DEFAULT_UART" RX/TX pins.

## Safety rules for shared pins
Never drive an FPGA pin that the RP2350 drives: pin 35 (clock from GPIO 21), and the SPI/CRESET/CDONE
pins. Every shared FPGA pin is safe to drive only while its RP2350 GPIO (table above) is an input.
Audited 2026-11-26: the iCEFARM default firmware configures no GPIOs, the original pulsecount only
GPIO 20 (input), and the v2 variants only inputs (plus LEDs 0/1/9, the clock on 21, CRESET 31 and the
SPI loader on 4-7). The USB-UART bridge is not compiled in (`ICE_USB_UARTx_CDC` undefined).
