# iCE40UP5K bitstream and tile structure (what we learned)

## Tools and formats
- Project IceStorm tools are installed in `/usr/local/bin`: `icepack`/`iceunpack` (.asc ⇄ .bin),
  `icebox_explain` (decode bits to named functions), `icebox_vlog` (bitstream → Verilog netlist),
  `icebox_colbuf` (check/fix column buffers), and the `icebox.py` library (chip database, wire tracing).
  Chip database: `/usr/local/share/icebox/chipdb-5k.txt` (copy in `docs/bitstream/`).
- yosys works. **nextpnr is broken** on this machine (missing libboost_filesystem 1.71), so
  **arachne-pnr** is used when a conventional place-and-route is needed (`-d 5k -P sg48`).
- `.asc` = text: a header per tile (`.logic_tile x y`, `.io_tile`, `.ramb_tile`, `.ramt_tile`,
  `.ipcon_tile`, `.dsp0_tile`, …), then 16 rows of 0/1. Edit at this level and let icepack lay out bits.

## Floorplan (UP5K, 26 × 32 tiles)
- 660 logic tiles (8 logic cells each = 5,280 LCs).
- RAM columns at x = 6 and x = 19 (RAMB/RAMT pairs, 42 bits wide).
- DSP/IPCON tiles on x = 0 and x = 25. IO tiles only at the top (y = 31) and bottom (y = 0).
- **The RAM columns split the logic into three islands: x 1–5, 7–18, 20–24.** Neighbour wires do not
  cross them; span wires do.

## Logic tile anatomy (16 rows × 54 columns = 864 bits; every bit has at most one function)
| Bits | Function | Count |
|---|---|---|
| cols 36–43, rows 2j / 2j+1 | LUT truth table of LC j (16 bits) | 128 |
| cols 44–45 | LC config (carry enable, DFF enable = B(2j)[45], set/reset, async) | 32 |
| cols 26–35 | LC input-pin muxes (32 pins × 5 bits) | 160 |
| col 50, rows 2,4,…,14 | LUT cascade enable (lutff_{j-1}/lout → lutff_j/in_2) | 7 |
| cols 14–25 | local track muxes (32 tracks × 5 bits) | 160 |
| cols 0–2, rows B2–B15 | clock / clock-enable / set-reset select | 30 |
| various (red regions) | span drivers (LC out → sp4/sp12) | 120 |
| various | span-to-span switches ("routing") | 160 |
| col 7, rows B8–B15 | column-buffer control (ColBufCtrl, one bit per global net) | 8 |
| B1[49], B1[50] | carry-in mux, CarryInSet | 2 |
| — | no function | 57 |

LUT bit k = output when (in3 in2 in1 in0) = k. Truth-table entry k sits at
`row 2j + LUT_PERM[k]//10, col 36 + LUT_PERM[k]%10` with
`LUT_PERM = [4,14,15,5,6,16,17,7,3,13,12,2,1,11,10,0]`. For LC0, entry 0 is B0[40].

## Copying tile bits (replication experiment)
- Writing one tile's 864 bits into all 660 logic tiles gives the same decoded configuration in every
  tile. Simulation shows 660 identical counters, and there are no shorts. **Connectivity is relative**:
  names like `neigh_op_lft_3` and `sp4_h_r_46` refer to positions relative to the tile.
- What breaks it:
  - **column buffers**: copying zeros over ColBufCtrl bits cuts the global clock (132 tiles). Fix
    with `icebox_colbuf -f`.
  - **other tile types**: the same bit positions mean different things in RAM/DSP/IPCON/IO tiles.
  - **span-to-span switches**: `sp4_h_l_37 ↔ sp4_h_r_0` replicated joins neighbours' driven wires.
  - **the raw .bin is not tile-ordered** (see below).

## .bin layout
- Always **104,086 bytes** from icepack, or **104,090** when the .asc has a `.comment` section:
  icepack then writes an empty comment block `ff 00 00 ff` before the sync word `7e aa 99 7e`.
  nextpnr-built files always have it.
- Each tile bit is one file bit. Within a tile: next column = +1 bit (−1 in the right-hand banks,
  which are mirrored); next row = +692 bits (one CRAM row). One tile right = +54 bits; one tile up =
  +11,072 bits (16 CRAM rows). Bank-specific bases.
- A CRC (2 bytes) near the end changes with any edit.

## Global clock and column buffers
Clock path: FPGA pin 35 → IO tile (12,31) io_1 → (D_IN_0 → span → local track → fabout) → `glb_netwk_4`
→ column-buffer enable (ColBufCtrl `B13[7]` for net 4, in logic tiles of rows 4/5, 14/15, 26/27) → tile
clock mux (`B2[0–2] B3[0,2] = 01100` selects net 4) → LC flip-flops. A design that uses a column must
enable its buffers. Run `icebox_colbuf -f` before packing (it only touches ColBufCtrl bits).
`icebox_vlog` simulation does NOT model column buffers.

## IceStorm database quirks we hit
- **Aliases in UltraPlus top/bottom IO tiles**: some switches are listed twice under different
  names with **identical bit patterns** (e.g. `span4_horz_r_10` / `span4_vert_b_10`;
  `span4_horz_r_0→span4_horz_l_12` / `span4_vert_b_0→span4_vert_t_12`). They are one physical
  switch. Contention and stray-switch checks must treat identical bits in one tile as one switch
  (fixed in `experiment_lib.contention_from_entries` and `span_route.checks`). iCEFARM's own
  nextpnr bitstreams show the same "false contention".
- Some database entries have fewer than 4 fields (check `len(e)`).
- `icebox_html` (per-tile bit pages) has no UP5K mode.
- The KiCad netlist `pico2-ice.xml` in the board repo is **stale** (lists an RP2040); don't trust it.
