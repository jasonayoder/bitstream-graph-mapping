# XC6200 references: what each says (compared 2026-11-29)

Files (downloaded 2026-11-29 with the user's approval):
- `xc6200_datasheet_v1.10_1997.pdf`: XC6200 data sheet v1.10, 24 Apr 1997 (73 pp. printed two per PDF page;
  copy hosted by TU Dortmund). Source: https://ls12-www.cs.tu-dortmund.de/daes/media/documents/teaching/courses/ws1213/ses/6kconf.pdf
- `xilinx_databook_1996.pdf`: 1996 Xilinx Programmable Logic Data Book (scan with OCR, 834 pp.); XC6200
  section = "Advance Product Specification" v1.0, 1 Jun 1996, book pp. 4-251..4-286 = PDF pp. 486-521.
  Source: https://ftp.mirrorservice.org/sites/www.bitsavers.org/components/xilinx/_dataBooks/1996_Xilinx_Programmable_Logic_Data_Book.pdf

## Agree (same text in both)
- One IOB per border cell position; some IOBs padless. "The array signals to and from the IOBs are generally
  just the signals which would have passed between two cells in the array."
- Function unit: any 2-input function, 2:1 multiplexers, constant 0 or 1, buffer/inverter, D register.
- Pads: pull-up/pull-down/slew bits; default pull-up off, pull-down off; during reset output drivers off and
  pull-ups on; outputs only enabled with OE asserted and a valid device-ID pattern.
- Power-up/reset clears all configuration memory and cell state registers.
- ArrayEnable/ArrayDToPad can be constant 0 or 1.

## Differ
- **Unavailable border inputs** of the length-4/16 multiplexers: 1996 "tied to ground thereby providing an
  abundant source of constant zeros and ones" (self-contradictory); 1997 "tied to ground or VCC", and the
  configuration section says all are grounded **except the Previous16 inputs to length-4 multiplexers, tied
  to VCC** (e.g. E4 mux at the East edge: MW=0, PW16=1, WCIn=0). 1997 is the corrected, more precise version.
- Scope: 1996 covers XC6216 only, architecture-level; **1997 adds the configuration-bit tables** (cell routing
  bytes, neighbour/X/Y multiplexer codes, IOB coding, Tables 7-21), the **itemised reset state (items 1-18)**,
  the padless-IOB table, XC6209/6236/6264, and more pinouts. 1996 gives numeric reset timing (2.5 us
  power-up init, 20 ns Reset pulse, 1.0 us recovery); 1997 uses symbols (TPRR, TWMR, TMRR).
- 1996 is the version contemporary with Thompson's experiment.

## Edge behaviour (1997 only; answers "what did Thompson's edge cells read?" as far as the documents can)
- A border cell's outside input is the IOB's neighbour output: West IOB "E" mux = PW4 (Sel 0) or DFromPad
  (Sel 1); North "S" = PN4/DFromPad; South "N" = PS4/DFromPad; East "W" = PE4/DFromPad (Tables 14, 19).
- After reset (Sel = 0): the IOB neighbour output is the previous length-4 wire, and the reset list says the
  border length-4 multiplexers select a clock/clear line "which is 0" (items 6-9). Unused cells: function
  units are cleared registers with constant clock, "output of all function units is a constant 0", and all
  neighbour outputs select F (items 2-3).
- So **if Thompson left unused IOBs and cells at their reset defaults, his edge cells read constant 0**. His
  paper does not say; this is an inference. Via DFromPad an unused pad would float after configuration
  (pull-ups follow RAM bits, default off), which would not be "a constant value".

## Other details useful for mode 5 (Thompson cell)
- Inputs are named by signal direction ("N" = northbound, arriving from the south). Neighbour output mux
  (Table 8): North out = F | N | E | W; South = F | E | W | S; East = F | N | E | S; West = F | W | N | S,
  i.e. F, straight-through, or a turning signal, never the signal from the side it drives. Matches our mode 5.
- Function-unit inputs X1/X2/X3 from N,S,E,W or N4,S4,E4,W4 (Table 9); most routing multiplexers invert.
- 3 configuration bytes per cell (24 bits, Table 7). Thompson's 18 bits/cell is plausibly a subset (e.g. 8
  output-mux bits + 2 bits each for X1-X3 neighbour choice + Y2/Y3 4 bits, with CS/M/RP and length-4
  selections fixed): **inference, not stated anywhere**.
