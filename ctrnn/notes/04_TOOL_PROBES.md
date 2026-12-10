# Tool and bitstream probes (plan tests T0.2–T0.7, 2026-12-10)

All offline. Three throw-away designs in `rtl/probes/`, each with the pins the board rules allow (clock in on 35,
data in on 26, outputs on 27 and 18): `probe_ebr_rom` (a block RAM pre-loaded as a ROM, read out serially),
`probe_mac16` (a DSP block as a 16 × 16 multiplier behind a serial shell), `probe_spram` (a single-port RAM written
then read back). Build with `tools/probe_flow.sh <name>`; outputs in `build/probes/<name>/`.

## 1. Do the installed tools build hard-block designs? (T0.2) Yes
| Probe | Hard blocks used | Logic cells | nextpnr clock estimate | Bitstream |
|---|---|---|---|---|
| `probe_ebr_rom` | 1 block RAM | 33 | 115.6 MHz | 104,090 bytes |
| `probe_mac16` | 1 DSP | 88 | 68.0 MHz | 104,090 bytes |
| `probe_spram` | 1 single-port RAM, 1 DSP (yosys put the test-pattern multiply on a DSP) | 43 | 86.7 MHz | 104,090 bytes |

- yosys 0.25 → nextpnr-ice40 (rebuilt, note 02) and yosys → arachne-pnr both complete for all three.
- The multiplier path (operand registers inside the DSP → multiplier → fabric register) is estimated at 68 MHz by
  nextpnr and 66.7 MHz by icetime. The datasheet's worst case is 50 MHz. 48 MHz looks reachable but is not proven;
  the hardware test H11 stays in the plan, and the real datapath should use the block's pipeline registers.
- `icetime` reports 46.5 and 45.3 MHz for the two RAM probes; that path is register → output multiplexer →
  output pad, not register to register.

## 2. Do tool-built bitstreams pass the safety checks? (T0.3) nextpnr yes, arachne-pnr no
Checked with the repository's own functions (`bgm.chip.interlock.firmware_check` = S3, `client_check` = S4, allowed
outputs pins 27 and 18):

| Probe | nextpnr S3 / S4 | arachne-pnr S3 / S4 |
|---|---|---|
| all three | ok / ok | **refused** (header bytes 39, 46, 52, 59 differ) / ok |

- S3 compares file bytes 0–63; bytes 28–63 are configuration data. The only tile bits inside them are row B14 of
  the bottom IO tiles (1,0) … (5,0) (found by setting every row of every tile and packing). arachne-pnr writes
  default bits into unused IO tiles; nextpnr leaves them zero. None of the pins this work may use sits in those
  tiles (ours are in IO tiles x = 12–22), so nextpnr output passes.
- Consequence: **nextpnr is the place-and-route tool for anything that may reach a board.** arachne-pnr is not used.
- `icebox_vlog` decodes all three designs (S4 depends on it), although it emits no DSP or single-port RAM cells.

## 3. A finding to design around: synthesis rewrites the DSP block
With `synth_ice40 -dsp`, yosys changed the explicitly instantiated `SB_MAC16` of `probe_mac16`: it moved the two
fabric operand registers into the block (`A_REG = B_REG = 1`, driven through the hold inputs) and changed the unused
adder fields. The function is the same and the timing better, but the cell is no longer what the source says. For a
datapath whose registers we place deliberately: instantiate the block with the registers wanted and synthesize
without `-dsp` (to be confirmed on the first real component).

## 4. Register-level simulation with what is installed (T0.4) Works for block RAM and DSP
- `sim/stream_tb.cc` is a software twin of the stream2 firmware: no clock edge before cycle 0; in every cycle the
  input bit is applied, the clock rises, the outputs are sampled. `tools/sim_stream.sh <probe> <bits>` builds the
  design with yosys' iCE40 cell models and CXXRTL and runs it. The same bit strings can later go to a board.
- Results (`tests/test_probes_sim.py`): the ROM probe returns all 256 pre-loaded words; the multiplier probe
  returns the exact signed × unsigned product for 25 corner pairs and 200 random pairs, two seeds.
- CXXRTL detail: after the clock edge the model must be evaluated once more before outputs show the new register
  values (the test bench calls `step()` twice). Without it every output appears one cycle late.
- **Not available:** yosys' model of the single-port RAM has a 16,384-step reset loop that stalls elaboration
  (stopped after 8 minutes and 0.9 GB). The single-port RAM needs its own simulation model before it is used. It is
  not needed for small networks.

## 5. Where block RAM contents live in the bitstream (T0.5) Measured and verified
- In the `.asc`, the 16 rows of a `.ram_data x y` block equal `INIT_0` … `INIT_F` of the cell (256 × 16 mode): row r
  holds words 16r+15 … 16r, most significant digit first. nextpnr writes a block only for RAMs in use; a file made
  by `iceunpack` lists all 30.
- In the 104,090-byte `.bin`, word w of the RAM whose lower tile is (x, y) is **two bytes, high byte first**, at
  ```
  offset = column + rows + stride · w + (10 if w ≥ 128 else 0)
  column = 88,646 for x = 6, 96,370 for x = 19
  rows, stride = (y − 1), 20 for y ≤ 19;   5,142 + (y − 21), 10 for y ≥ 21
  ```
  The checksum is CRC-16-CCITT (start value 0xFFFF) over bytes 12 … 104,084, stored high byte first in bytes
  104,085–104,086.
- How it was established (`tools/bram_map.py`): 18 index patterns packed with icepack give the position of each of
  the 122,880 bits; the closed form above matches all of them; and for three random images of all 30 RAMs,
  patching an all-zero image with this map and recomputing the checksum reproduces icepack's output exactly.
- This is the specification of the bitstream patcher (plan path A): a parameter is two bytes at a known offset.

## 6. DSP configuration bits (T0.6) Decode as IceStorm's table; not yet all sites
`icebox_explain` shows the multiplier's settings as `IpConfig CBIT_n` entries in the block's four tiles, at the
positions IceStorm's `dsp_config_db` gives (input registers, output selects, signedness), for the block at (25,23)
(nextpnr's placement) and (25,15) (arachne-pnr's). Still open: all eight sites, in particular (0,15), whose table
entry differs. That is covered by the hardware component test H5.

## 7. Broccoli's compiler on small examples (T0.7) Not usable for this datapath yet
- Release tried: Loom v0.16.1 (2026-10-13), the latest release of github.com/broccolimicro/bok (the project was
  renamed from Loom to Bok after it), asset
  https://github.com/broccolimicro/bok/releases/download/v0.16.1/lm-linux.deb (sha256 `ab31a1e8…37b4f7`).
- The binary needs glibc 2.38; this host has 2.35. It runs in a container: `tools/bok/Dockerfile` builds
  `ctrnn-bok:0.16.1` (352 MB) from the `ubuntu:noble-20251013` image already on the host plus the package's
  dependencies. Nothing is installed on the host; remove with `docker rmi ctrnn-bok:0.16.1`. Runs used
  `--network none`.
- Inputs: `tools/bok/examples/untyped.wv` and `typed.wv`, built with `lm build --timing clocked`.
- Results:
  1. `add` and `mul` compile to clean Verilog modules with valid/ready ports and one output register.
  2. Data ports are always 8 bits wide. With fixed-point channel types in the signature, `mul` still came out with
     8-bit ports.
  3. A typed variable (`var fixed<32,-23> acc`) is a parse error in this release.
  4. The multiply-accumulate loop (`mac`, untyped) compiles to wrong Verilog: the accumulator is a 1-bit register;
     a `$true(...)` call is left in the output, which is not Verilog; and the inputs W and O are acknowledged
     without checking that they are valid. The build also printed an internal error about a non-flat graph.
- Assessment: the released compiler cannot yet express this datapath (wide fixed-point data, an accumulating loop,
  memories, hard blocks). The repository's main branch documents typed fixed-point and may be further along; it was
  not built. For now the datapath is hand-written Verilog, keeping Broccoli's conventions that do help: valid/ready
  channels between components where they pay, a gold model per component, randomized channel-level tests.

## 8. Summary of answers
| Plan question | Answer |
|---|---|
| T0.2 tools build hard-block designs? | yes, with yosys + nextpnr |
| T0.3 pass S3 and S4? | nextpnr output yes; arachne-pnr output is refused by S3 |
| T0.4 simulation with installed tools? | yes for block RAM and DSP (CXXRTL); single-port RAM needs its own model |
| T0.5 block RAM ↔ bitstream map | closed form, verified on all bits |
| T0.6 DSP bits | match IceStorm's table at two sites; all eight still to test |
| T0.7 Bok | released version not usable for this datapath; conventions adopted |
