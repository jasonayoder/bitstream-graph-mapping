# Safety checks: the fast check, and keeping templates and firmware safe (binding)

**What this page is.** The rules that keep every bitstream sent to a board safe now that bgm can skip the slow full
decode for most bitstreams (WORKLOG item 16). They extend the [operations and safety rules](operations.md) and are
binding like them: any new template, mode, firmware or change to the safety code follows them **before** it may use
the fast check. When in doubt, the full check runs — that is always safe, only slower.

## The danger, in one paragraph
The RP2350 drives two FPGA pins: **pin 26** (the circuit's input, with no series resistor) and **pin 35** (the clock).
If a design also made the FPGA drive one of them, two outputs would fight on one wire, which can damage the board.
Whether an FPGA pin can drive is decided by its IO cell's *pin-configuration bits* (IceStorm calls them the IO cell's
`PINTYPE`, input-enable and pull-up bits): a pin configured as input only never drives, whatever signal the fabric
routes towards it.

## The checks, layer by layer

| Layer | Where | What it checks | When it runs |
|---|---|---|---|
| **S3 firmware interlock** | the RP2350 firmware, and the same check on the PC | size, header, the output-enable bits of pins 26 and 35 | every bitstream, always, unchanged |
| **S4 client verifier** (full check) | the PC | decodes the whole bitstream with IceStorm (≈ 2.9 s) and allows only the expected IO ports | every bitstream without a safety mask; with a mask, every bitstream outside it, the first one and every 100th one |
| **Fast check** (safety mask) | the PC | the bitstream differs from a fully verified *base* only in bits a genome can change (≈ 0.1 ms) | with a validated mask for this template |

The fast check never refuses on its own and never replaces S3: it only decides that a bitstream does not need the
full decode. A bitstream with any bit outside the mask goes through S4 as before. If a sampled full check ever refuses
a bitstream the mask accepted, the run stops (`SafetyError`) — the mask is wrong and must be investigated.

## Why the fast check is safe
1. The **base** bitstream — the template with the all-zero genome — passes S3 and S4.
2. Every configuration bit a genome of the mode can change has been found by compiling every value of every group of
   genome bits that act together, plus random genomes, and every one of them is a **logic or routing bit**: in logic
   tiles a logic-cell setting, a buffer or a routing switch; in IO tiles only a buffer or a routing switch (the routes
   that carry the output node's signal to pin 27). None is a pin-configuration bit, IO bank, PLL, RAM, DSP, global
   network, column buffer or configuration-control bit — `bgm safety build` refuses to build a mask otherwise.
3. **Block-RAM contents** (mask version 2, since 2026-12-14, WORKLOG item 15; the user's approval of this rule change,
   2026-12-14) may also differ: the 15,360 bytes that hold the data of the 30 block RAMs. They are data the fabric
   reads — not configuration of any IO cell, and not the RAM tiles' own configuration bits, which stay forbidden.
   `bgm safety build` allows them only after IceStorm confirms, in this template's own base bitstream, that exactly
   those bytes are block-RAM data (the layout stored in `src/bgm/data/bram_layout.json`, `bgm.chip.bram`), and it
   validates the mask with circuits whose block-RAM contents are random (fast and full check must both accept them).
4. So a bitstream that differs from the base only in those bits has **the base's pin configuration**: pins 26 and 35
   stay input-only. The only other bytes allowed to differ are the bitstream's 2-byte checksum; a wrong checksum makes
   the FPGA reject the whole configuration (nothing is driven).
5. The mask is used only while the template still compiles to the exact base it was built from (a fingerprint), and
   only with the safety rules it was built under (a second fingerprint of S3's data, S4's allowed ports, the list
   of allowed bit kinds and the block-RAM layout). Any change to the template or to a rule makes the mask invalid; the full check runs until it
   is rebuilt.
4. **Wire connections in block-RAM tiles** (mask versions 3 and 4, 2026-12-24, WORKLOG item 22). On the full
   22 × 30 fabric the routes that carry the output of 12 selectable nodes to pin 27 pass through RAM column 19, so 39
   changeable bits lie inside RAM tiles. Verified before the change: node genes never change a RAM-tile bit; only the
   output pin gene does. Two kinds of bit may change there, and nothing else:
   - **routing switches** (entries IceStorm names `routing`, e.g. `routing sp12_h_l_23 sp12_v_t_23`): a connection
     between two long ("span") wires — user's approval 2026-12-24: "1 seems fine, this is just to jump the RAM columns";
   - **buffers between two span wires** (e.g. `buffer sp12_v_b_3 sp4_v_b_13`; the rule requires BOTH ends to be span
     wires, `SPAN_BUFFER` in `safety_mask.py`): the same routes stepping from one long wire to another — user's
     approval 2026-12-26: "Buffers between ram tiles seems fine, just document clearly".

   Still forbidden in RAM tiles: the RAM's own configuration (`RamConfig`), buffers into the RAM or onto a tile's local
   tracks, column buffers, clock and enable settings. Why this is safe: whether FPGA pins 26 and 35 can be driven is
   decided only by pin-configuration bits in IO tiles, which no mask allows; a wire connection in a RAM tile can only
   change which internal wires carry a signal. The mask's validation is unchanged (the pins' output-enable bits and 500
   random outside bits must be refused; fast and full check must agree on 200 random circuits), and a sampled full
   check runs during every hardware run.

**What a genome may change, by tile type (the complete list, mask version 4):**

| Tile type | May change | Never |
|---|---|---|
| logic | logic-cell settings (`LC_`), buffers, routing switches | column buffers, carry-in constants, anything else |
| IO | buffers and routing switches of the output routes | pin type, input / output enable, pull-ups, IO bank, PLL |
| block RAM | routing switches; buffers between two span wires | RAM configuration, buffers into the RAM or onto local tracks |
| block-RAM contents | the 15,360 data bytes (item 3) | — |
| DSP, IP, global networks, configuration control | nothing | everything |

For the standard fabric (twoin 8×8 with pin gene), 2,400 configuration bits can change — 2,361 in logic tiles, 39
routing/buffer bits in the IO tiles next to pins 26/27 — and the mask was validated with 200 random circuits on which
the fast and the full check agree, the four output-enable bits of pins 26/35 refused, and 500 random bits outside the
mask refused.

**Patches and the board's own changes (firmware version 4).** With `backend.params.upload: patch` the PC still builds
and checks every complete bitstream as above; it then sends only the bytes that differ from a base the board holds,
and the firmware rebuilds the bitstream, refuses it unless its CRC-32 equals that of the bytes the PC checked, and runs
its interlock (S3) on it before loading. When the firmware changes block-RAM contents on its own (the bench, `R`), it
touches only the block-RAM data bytes and the checksum, after checking that its base has the expected block-RAM
section, and runs S3 on every result.

## Before a new or changed template or mode may use the fast check
1. **Build the template as usual** (`finish_template` checks that no genome changes the column buffers).
2. **Declare the mode's `safety_groups()`**: genome bits whose effect on the configuration depends on each other go
   in one group (e.g. a node's input choices that share routing; a truth table assembled from several fields); every
   other bit alone. A missing dependency cannot make the check unsafe (an unexpected bit goes to the full check), only
   slower — but a group that is too large makes the build slow (2^n values).
3. **Build the mask:** `bgm safety build <config.yaml>` (minutes to an hour; once per template and variant). It must
   pass every step: base passes S3 and S4; no changeable bit outside the allowed kinds; every bit maps to exactly one
   bit of the `.bin`; fast and full check agree on random circuits; the pins' output-enable bits and random bits
   outside the mask are refused. A failure stores nothing.
4. **Check it is in use:** `bgm safety status <config.yaml>`; a run's `summary.json` reports how many bitstreams the
   fast and the full check cleared (`safety_checks`).
5. **If a build reports a forbidden bit** (`UnsafeModeError`): stop. A genome of that mode can reach an IO
   configuration bit — that is a template or mode bug to understand, not a mask to work around. The mode keeps the
   full check meanwhile.
6. **Never edit, copy or move a mask file by hand**, and never commit masks: they live in `~/.cache/bgm/safety/`
   and are rebuilt from the code.
7. **Raise `TEMPLATE_VERSION`** when a template's content changes (as before); the base fingerprint catches a changed
   template anyway.

## New or changed firmware, and any new pin the RP2350 drives
1. Every FPGA pin the RP2350 drives must be (a) in `src/bgm/data/interlock.json` with its output-enable bits, so S3
   refuses any design that could drive it — on the PC and in the firmware, whose `interlock.h` is generated from that
   file by the firmware's `gen_interlock_h.py` (never edited by hand); (b) an allowed *input* of the client verifier
   (S4); (c) an input-only pin in every template.
2. Changing any of these changes the safety rules' fingerprint: **every mask becomes invalid** and the full check runs
   until the masks are rebuilt (`bgm safety build` for each config in use, or `bgm safety rebuild` for every stored
   mask) — which re-verifies every base under the new rules.
3. A new firmware must show, with a deliberately bad bitstream sent through a disarmed build (rule S8), that its
   interlock refuses it, before any evolved bitstream is sent.
4. Firmware changes, new images and anything that re-flashes boards need the user's go-ahead (as always).

## Changes to the safety code itself
`src/bgm/chip/safety_mask.py`, `src/bgm/chip/interlock.py`, the `ALLOWED` list of bit kinds, `ALLOW_BRAM_DATA`,
`safety_groups()`, `src/bgm/data/interlock.json`, `src/bgm/data/bram_layout.json`, `src/bgm/chip/bram.py` and the
firmware's `patch.h` are safety code: change them only with the user's approval, run the full test suite
(including the slow tests) and rebuild and validate the masks afterwards.

## Turning it off
`backend.params.safety: full` in a config makes a run use the full check for every bitstream (S3 and S4, as before
item 16); `backend.params.safety_sample: N` sets how often a bitstream inside the mask still gets the full check
(default every 100th, and always the first).

Code: [`src/bgm/chip/safety_mask.py`](../../src/bgm/chip/README.md), the backends'
[`_build`](../../src/bgm/backends/README.md); the measurement behind it: [`timing/README.md`](../../timing/README.md);
the feasibility study: `tools/analysis/evolvable_bits.py`.
