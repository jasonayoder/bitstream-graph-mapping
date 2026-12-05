# J3 wiring: evidence from the datasheets

Why the wiring of [the annotated pinout](../figures/pico2ice_J3_wiring.png) uses J3-9, J3-19, J3-37 and J3-31.

![Evidence](../figures/J3_wiring_evidence.png)

| Claim | Source (local copy in `refs/`, not in git) |
|---|---|
| J3-9 = ICE_27, J3-10 = ICE_26, J3-19 = ADC1, J3-37 = ADC3, J3-31/32 = GND, J3-35 = VBUS, J3-36 = Vin; the J3 header is not fitted (DNP) | pico2-ice Rev2 schematic, connector J3 — `refs/pico2-ice/repo-pico2-ice/Board/Rev2/pico2-ice.pdf` (single A2 sheet) |
| ICE_27 ↔ RP2350 pin 20 = GPIO20; ICE_26 ↔ pin 25 = GPIO24; ADC1 ↔ pin 52 = GPIO41_ADC1; ADC3 ↔ pin 54 = GPIO43_ADC3 (RP2350B, QFN-80) | same schematic, U1 |
| ICE_27 = FPGA package pin 27 (IOT_38b), ICE_26 = pin 26 (IOT_39a) | same schematic, U6 (iCE40UP5K-SG48) |
| On QFN-80, ADC channel 1 = GPIO41, channel 3 = GPIO43, channel 8 = temperature sensor | RP2350 datasheet §12.4.2.1, Table 1172, PDF page 967 (printed 966); AINSEL text on PDF page 968 — `refs/rp2350/rp2350-datasheet.pdf` |
| GPIO41_ADC1 = package pin 52, GPIO43_ADC3 = pin 54, both "Digital IO / Analogue", "User IO or ADC input" | RP2350 datasheet, QFN-80 pin table, PDF page 1334 (printed 1333) |
| FPGA pin 27 = IO cell (18,31,1) on the bitstream side, read by RP2350 GPIO 20 | measured on hardware 2026-11-26 ([history/03](../history/03_SPAN_ROUTING_AND_IO.md)) |

## The original pico-ice (RP2040) — checked 2026-12-04

Source: [tinyvision-ai-inc/pico-ice](https://github.com/tinyvision-ai-inc/pico-ice), `Board/Rev1`, `Rev2`, `Rev3`
`pico-ice.pdf` (local clone `refs/pico-ice/repo-pico-ice`). All three revisions agree:

| Net | RP2040 pin | J3 hole | Note |
|---|---|---|---|
| ICE_27 (FPGA pin 27) | pin 2 = **GPIO0** (digital only, no ADC) | J3-9 | same J3 position as on the pico2-ice |
| ICE_26 (FPGA pin 26) | pin 6 = GPIO4 | J3-10 | |
| ICE_DONE_ADC0 | pin 38 = GPIO26_ADC0 | J3-17 | FPGA config-done: not usable |
| **ICE_RST** | pin 39 = **GPIO27_ADC1** | — | FPGA reset (100 kΩ pull-down holds the FPGA in reset) |
| ADC2\|PB | pin 40 = GPIO28_ADC2 | J3-19 | shared with a push button |
| ADC3 | pin 41 = GPIO29_ADC3 | J3-21 | only J3 on this net: clean |

Consequences for a VarMax experiment on a pico-ice:
- **Wiring is needed:** FPGA pin 27 reaches no ADC. Use J3-9 (ICE_27) → **J3-21 (ADC3, GPIO29)**; avoid J3-19
  (push button) and J3-17 (FPGA done).
- **The iCEFARM VarMax firmware cannot be used as is:** it samples GPIO27 = ADC1 (its comment assumes "GPIO 27 = ADC1,
  connected to FPGA ICE_27"). On the pico-ice GPIO27 is the FPGA reset line; `adc_gpio_init(27)` would release the pin
  and the pull-down would hold the FPGA in reset. A pico-ice build must sample ADC input 3 (GPIO29) and must not touch
  GPIO27; it is also built for the pico2-ice (RP2350) today and needs an RP2040 build.
