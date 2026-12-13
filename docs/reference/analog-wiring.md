# Analog readout wiring (pico2-ice J2/J3): channels, parts, procedure

The one place for wiring FPGA outputs to the RP2350's ADC inputs: why, which pads, what is fitted today, parts, step-by-step
procedure, checks, and what firmware/software exists or is still needed. Consolidated 2026-12-11 from
[journal 09 — tone discrimination plan, §11](../history/09_TONE_DISCRIMINATION_PLAN.md) (tone discrimination plan, analog readout, 27–30 Nov), the
board's KiCad file and [J3 wiring evidence](j3-wiring-evidence.md). Lab facts (which board is wired) live in
`lab/yatima/boards.yaml`; hardware rules in the [operations guide](../guide/operations.md) (binding).

## Status (2026-12-11)
| Board | Wiring | Used for |
|---|---|---|
| **I** (28D025075881B72E) | J3 header soldered; **plain wire J3-9 (ICE_27) → J3-19 (ADC1)** = channel 1, raw. No RC integrator. | VarMax, pulse count, oscillation MAP-Elites (journals 22–26) |
| **A** (C47D0549D1C3DCA2) | none — earmarked for the second analog wiring (raw + RC, layout A below) | — |
| others | none (ADC pads float: the ADC reads noise) | digital readout only |

Open (STATUS "Later"): the integrator RC parts; wire a second analog board.

## Why an analog readout
- The digital readout (RP2350 GPIO 20 reads FPGA pin 27 as 0/1; edge counts and high time) is blind to voltages between
  the logic thresholds, to runt pulses that never cross the input threshold and to glitches shorter than ~13 ns.
  Thompson's tone discriminator integrated the analog output **voltage**; his threshold-only attempts failed.
- **On an unmodified pico2-ice no FPGA user pin reaches an ADC.** RP2350B ADC0–7 = GPIO 40–47; ADC0 = FPGA CDONE
  (configuration pin, unusable); ADC1–7 go only to pads of the **unfitted** headers J2/J3 (ADC2 also to the BOOT button
  network). So every analog channel needs one link on the header: FPGA output pad → ADC pad.

## Pinout and channels
![J2/J3 analog channels](../figures/pico2ice_analog_channels.png)

Drawn from the Rev2 KiCad board file by `tools/analysis/draw_analog_wiring.py` (`--check` re-verifies the pad table against the
file; SVG: `docs/figures/pico2ice_analog_channels.svg`). Component side up, USB-C at the bottom; **pin 1 (square pad) is
at the end away from USB-C**. J2 runs along the left long edge, J3 along the right one; odd pins form one column, even
pins the other. J3's odd column (the one with pins 9, 13, 19, 31, 37) is the **inner** one, 3.81 mm from the right edge
(even column 1.27 mm); J2's odd column is the outer one. Holes are plated, drill 1.0 mm, pad 1.7 mm, 2.54 mm pitch.

The original annotated pinout with the layout-A wires ①–③ (raw, resistor, capacitor):
[figures/pico2ice_J3_wiring.png](../figures/pico2ice_J3_wiring.png) (SVG `pico2ice_J3_wiring.svg`).

**Channels (at most 7 per board)** — each pairs an FPGA pin that is also read by an RP2350 GPIO (so every channel keeps
its digital readout) with one ADC pad:

| Ch | FPGA output pad (GPIO) | ADC pad (GPIO) | Other parts on the ADC net | Notes |
|---|---|---|---|---|
| 1 | ICE_27 = **J3-9** (GP20) | ADC1 = **J3-19** (GP41) | none | **fitted on board I (raw)**; the output of the single-output templates; iCEFARM's VarMax reads ADC1 |
| 2 | ICE_25 = J3-5 (GP30) | ADC3 = J3-37 (GP43) | none | in layout A, ADC3 instead carries the RC copy of pin 27 |
| 3 | ICE_23 = J3-6 (GP25) | ADC4 = J3-38 (GP44) | none | |
| 4 | ICE_19 = J3-7 (GP23) | ADC5 = J3-39 (GP45) | R30 (not fitted) to the TL431 VREF option | clean while R30 stays unfitted |
| 5 | ICE_18 = J3-8 (GP27) | ADC6 = J3-40 (GP46) | R31 (not fitted) | clean |
| 6 | ICE_11 = J2-19 (GP29) | ADC7 = J2-39 (GP47) | R29 2.2 kΩ in series + D7 Schottky clamp to +3V3 | protected input; for RC use ~7.8 kΩ external (total ≈ 10 kΩ); slight diode leakage |
| 7 | ICE_21 = J3-11 (GP26) or ICE_20 = J3-12 (GP22) | ADC2 = J3-21 (GP42) | R33 5.1 kΩ to USB_BOOT (R32 10 kΩ pull-up, BOOT button SW1) | ≈ 15 kΩ pull-up, pressing BOOT pulls it low: **raw only** (an RC would form a divider), or remove R33 |

Spare digital-only FPGA pin with a GPIO: ICE_9 = J2-22 (GP28). The FPGA-pin ↔ GPIO pairs are from the Rev2 schematic
and the annotated pinout. Template side: pins 27, 25, 23 sit in top IO tiles; 18, 19, 20, 21, 9, 11 in bottom IO tiles.

**Never use / keep clear:** ICE_26 = **J3-10** (tone input, driven by the RP2350 GPIO 24 with no series resistor —
directly beside J3-9), ICE_35 = J2-18 (clock, GPIO 21), the configuration SPI J3-1…4, ICE_DONE = J3-17, ICE_RST = J2-2,
the FPGA LEDs J3-18/20/22, and **VBUS J3-35 / VIN J3-36 (5 V)** — directly beside ADC3 (J3-37) and ADC4 (J3-38).

## Two layouts
**Layout A — one circuit, raw + RC on pin 27 (the plan of 27 Nov; board I has the raw half).**

- ① plain wire J3-9 → J3-19 (ADC1, raw). Also what iCEFARM's VarMax state reads (it reads ADC input 1).
- ② 10 kΩ J3-9 → J3-37 (ADC3) and ③ 100 nF J3-37 → J3-31 (GND): RC low-pass / integrator, τ = R·C = 1 ms.

Why both: VarMax rewards fast changes that an RC would smooth away, so the raw path stays a plain wire, and the
integrator for the tone task goes to a second ADC. The tone firmware already reads exactly these two inputs.

**Layout B — up to 7 circuits, one channel each.** Link each channel's FPGA pad to its ADC pad, raw (plain wire) or RC
(series R into the ADC pad, C from the ADC pad to GND). It needs firmware and software work first (below).

## Parts
For layout A on one board (quantities include spares; verify suffix and stock before ordering):

| # | Part | Spec | Qty | Example |
|---|---|---|---|---|
| 1 | Header for J3 (and J2 for channel 6) | 2×20, 0.1" (2.54 mm), straight, through-hole, male | 2 | Sullins PREC020DAAN-RC (DigiKey S2012EC-20-ND) |
| 2 | Resistor, integrator | 10 kΩ, 1 %, metal film, 1/4 W, axial | 10 | Vishay/Dale CMF55 or Yageo MFR-25 |
| 3 | Capacitor, integrator | 100 nF **film** (PET/PP), 50–63 V, 5 mm pitch | 5 | WIMA MKS2 100 nF 63 V (MKS2C031001A00…), KEMET R82, Panasonic ECQ-E |
| 4 | Spare τ values | 4.7 k, 22 k, 47 k, 100 k (1 %); film 47 nF, 220 nF, 1 µF | 5 each | same series (τ 0.5–100 ms) |
| 5 | Jumper leads | female–female 0.1" Dupont, 10–15 cm | ≥ 10 | any |
| 6 | Mini breadboard or perfboard | 170-point mini breadboard, or 0.1" perfboard | 1 | any |
| 7 | Hook-up wire | 26–30 AWG solid, for raw links | 1 m | any |

For layout B add per RC channel one R + one C (channel 6: ~7.5–7.87 kΩ instead of 10 kΩ, because the board already
has 2.2 kΩ in series; channel 7: raw wire only, unless R33 is removed). A C0G 100 nF ceramic is an acceptable
substitute for film; avoid X7R (capacitance drops with DC bias and temperature, microphonic — bad for comparing tiny tone
differences).

Optional, only if ADC noise turns out to limit the digital summation: a true resettable integrator (rail-to-rail op-amp,
e.g. MCP6002, plus an analog switch, e.g. TS5A3166, driven by a spare RP2350 GPIO) — needs firmware changes.

**Solderless options** (instead of soldering a header):

1. Pogo-pin edge clip (recommended): 2.54 mm single-row spring clamp, jaw depth ≥ 5 mm, pointed/crown tips,
   removable pins; two short clips (J3 holes 5–10 and 16–19 of the odd column) are easier than one long one. Leave the
   position over VBUS (J3-35) empty, and make sure the clip's pins are not bused.
2. Bent component leads (fallback): R/C leads (0.5–0.6 mm) through the 1.0 mm holes, bent against the barrel, taped
   with Kapton. Fine for sanity checks; contact quality uncertain.
3. Press-fit "hammer header" (2×20 for 1.0 mm holes): solderless but semi-permanent; hammering a board in the hub is
   risky.

**Tools:** soldering iron with a fine tip, solder, flux, desoldering wick, flush cutters, multimeter (continuity and
resistance), ESD strap, Kapton tape (to mask J3-10, 35, 36, 38, 39 when not used), a label for the board (for example
"ADC mod: J3-9→19 raw, J3-9→10k→37 RC").

## Finding the holes
Count along a column from the end **away** from USB-C (hole 1 = pins 1/2):

| Pad | Column | Hole | | Pad | Column | Hole |
|---|---|---|---|---|---|---|
| J3-5 (ICE_25) | odd | 3 | | J3-6 (ICE_23) | even | 3 |
| J3-7 (ICE_19) | odd | 4 | | J3-8 (ICE_18) | even | 4 |
| **J3-9 (ICE_27)** | odd | **5** | | J3-10 (ICE_26, tone — keep clear) | even | 5 |
| J3-11 (ICE_21) | odd | 6 | | J3-12 (ICE_20) | even | 6 |
| J3-13 (GND) | odd | 7 | | J3-14 (GND) | even | 7 |
| **J3-19 (ADC1)** | odd | **10** | | J3-21 (ADC2) | odd | 11 |
| J3-31 (GND) | odd | 16 | | J3-35 (**VBUS**) | odd | 18 |
| **J3-37 (ADC3)** | odd | **19** | | J3-38 (ADC4) | even | 19 |
| J3-39 (ADC5) | odd | 20 | | J3-40 (ADC6) | even | 20 |
| J2-19 (ICE_11) | odd (outer) | 10 | | J2-39 (ADC7) | odd (outer) | 20 |

## Procedure (one board)
1. **Unplug the board's USB cable** (iCEFARM marks it missing; when it is plugged back in, the worker flashes the default
   firmware and it returns to `available` by itself). Stop experiments on that board first; ESD care.
2. Fit the header (or clip), then build the links: raw = plain wire; RC = R from the FPGA pad to the ADC pad on a mini
   breadboard/perfboard, C from the ADC pad to GND (J3-31 or J3-13). Mask unused neighbours with Kapton.
3. **Before power, continuity checks** (multimeter): **no** connection J3-9 ↔ J3-10, J3-8, J3-7, J3-11;
   J3-19 ↔ J3-17, J3-18, J3-20, J3-21; J3-37 ↔ J3-35, J3-36, J3-38, J3-39 (and the same for every other channel's
   neighbours); J3-31 ↔ USB-C shell **connected** (confirms GND and the numbering). Expect ~0 Ω J3-9 ↔ J3-19 (raw) and
   ~10 kΩ J3-9 ↔ J3-37 (RC).
4. Plug it back in; wait for `available` in iCEFARM; health check (`tools/hardware_checks/health_check_serial.sh <letter>` →
   `1/1 evaluations passed`).
5. Analog sanity checks with the `tone` firmware (it streams ADC1 and ADC3 and reports both per segment in 0.1 mV):

    | Step | Design | Expected ADC mean | Proves |
    |---|---|---|---|
    | A1 | constant 0 | ADC1 and ADC3 ≈ 0 mV | wiring, ADC zero |
    | A2 | constant 1 | both ≈ 3300 mV | full scale, polarity |
    | A3 | tone passthrough, 1 kHz then 10 kHz | both ≈ 1650 mV mean (raw ADC1 noisy sample to sample, ADC3 smooth) | integrator; compare with the digital high time |
    | A4 | tone inverter | ≈ 1650 mV | — |

    Reference values from board I (raw ADC1, 2026-12-11 raw log): constant 0 → ~4 mV; a 99.9 %-high glitchy circuit
    (rank 391) → ~2,960 mV. An unwired ADC3 floats (~610 mV).
6. Record the board in `lab/yatima/boards.yaml` (wiring, date), and update the Status table above.

## Electrical notes
- **RP2350 ADC:** 12 bit, 9.2 ENOB, 500 kS/s in total (48 MHz ADC clock), 0–3.3 V, shared by all inputs in round robin
  (2 inputs → 250 kS/s each; 7 → ~71 kS/s each). The input is capacitive (~1 pF while sampling); the effective input
  impedance is > 100 kΩ even at 500 kS/s (datasheet §12.4.3) — a raw wire barely loads pin 27, but board I's duty
  cycle does differ slightly from unwired boards ([journal 24 — digital vs analog readout](../history/24_DIGITAL_VS_ANALOG_PROXY.md)).
- **ADC pins are only ever analog inputs**: the firmware calls `adc_gpio_init` (digital input buffer and pulls off) and
  never drives them, so a raw wire onto an FPGA output is safe. With a 10 kΩ series resistor the current stays
  < 0.33 mA.
- **RP2350-E9** (A2 stepping; fixed in A3 and later): a GPIO with its digital input enabled and its voltage between the
  logic thresholds can source ~120 µA and float near 2.2 V. Not an issue for the ADC pins (input buffer off). The paired
  digital GPIO of each channel has its input enabled, so a weakly driven or undriven FPGA output could be pulled up a
  little on an A2 chip; the steppings of our boards are not recorded.
- **τ choice:** 10 kΩ × 100 nF = 1 ms. The firmware already integrates digitally (it sums ADC samples per segment —
  an integrator reset at every tone, like Thompson's), so the RC is a physical low-pass / anti-alias stage. Spares
  give τ from 0.5 ms to 100 ms.

## Firmware and software status
- **Today:** every `tone` firmware (tone2/tone3) streams **ADC1 (raw, GP41) and ADC3 (RC, GP43)** in round robin at
  250 kS/s each by DMA into an 8 KB ring (8.2 ms), and reports per segment `adc1_01mv`, `adc3_01mv` (means in 0.1 mV)
  and the ADC1 variance (`var1_dec_x100`, `var1_raw_x100`); `adc_overrun=1` flags lost data; `report=adc` puts the sum
  of the ADC3 means after `pulses:`. So layout A is fully supported; channels 2–7 are not read by any firmware yet.
- **Already there for multiple outputs (digital):** the `stream` firmware (stream2, `outs=`) samples several FPGA
  output pins, and the client verifier S4 allows exactly the channel pins as outputs
  (`STREAM2_OUTPUT_PINS` = 27, 18, 19, 20, 21, 23, 25, 9, 11 in `src/bgm/chip/interlock.py`; 26 and 35 never).
- **Needed for layout B** (each a user go-ahead): ADC round robin over up to 7 inputs in the `tone` firmware (with the
  per-pin digital readout of stream2), multi-output tone templates (one grid per output; top IO tiles for 27/25/23,
  bottom for 18/19/20/21/9/11; the tone fanned out), the matching firmware interlock S3 check, and a decision on
  simultaneous circuits, which interact physically on one die.
- iCEFARM's own VarMax (`variance`) state reads ADC input 1 — but do not use it (it hung and left a board stuck,
  `lab/yatima/README.md`); bgm's tone firmware gives the same variance.

## Sources
- pico2-ice Rev2 schematic and KiCad board (`refs/pico2-ice/repo-pico2-ice/Board/Rev2/`, not in git; links in
  [REFERENCES_INDEX](../history/REFERENCES_INDEX.md)): connector pads and nets, R29/D7, R30, R31, R32/R33, hole geometry.
- RP2350 datasheet (`refs/rp2350/rp2350-datasheet.pdf`): ADC §12.4 (channels on QFN-80, 500 kS/s, ENOB, input
  impedance), erratum RP2350-E9 (Appendix D.5.1).
- Evidence for the J3 pin identities: [j3-wiring-evidence.md](j3-wiring-evidence.md).
- History: [09 §11](../history/09_TONE_DISCRIMINATION_PLAN.md) (decisions, VarMax interaction, stage A),
  [22](../history/22_VARMAX_INPUT_FREE.md)–[24](../history/24_DIGITAL_VS_ANALOG_PROXY.md) (board I in use).
