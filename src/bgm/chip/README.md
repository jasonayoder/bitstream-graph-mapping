# bgm/chip — what we know about the iCE40UP5K FPGA

**What it does.** The lowest layer: facts about the chip on the pico2-ice board, taken from Project IceStorm's open
chip database. Where each logic cell's look-up-table and flip-flop bits sit in a tile, which pins connect to which IO
cells, the IO configuration every design shares (the **IO template**: clock from pin 35 onto a global network, input
pin 26, output pin 27), and the **safety interlock**: the rule that no design may drive FPGA pins 26 or 35, because
the board's RP2350 microcontroller drives them (two outputs driving one wire could damage the hardware).

**Why it matters.** Everything above (routing, modes, bitstreams) relies on these positions being exactly right; they
were checked bit for bit against the hardware-proven research code. The interlock is the most important safety rule
of the project (docs/guide/operations.md): every bitstream is checked against it on the PC before sending, and the
firmware checks it again on the board.

**How it connects.** `route/`, `modes/`, `phenotype/` read the tables and the template; `backends/icefarm.py` calls
`interlock.verify_file` on every bitstream. Fixed data comes from `data/`.

| File | What it does |
|---|---|
| `env.py` | access to IceStorm (its Python modules and command-line tools), empty/new chip configurations, the pin map, helpers to set and read bits in a tile |
| `tables.py` | logic-tile tables: positions of the LUT and flip-flop bits, the local track and input multiplexer patterns |
| `template.py` | the IO template shared by all modes; switching extra pins to outputs (multi-output designs) |
| `bram.py` | block RAM inside a bitstream, the bitstream's checksum (CRC-16) and *patches* (only the bytes that differ from a base): the PC side of firmware version 4 and the reference its C code is tested against (WORKLOG item 15) |
| `safety_mask.py` | the fast safety check: builds, validates and stores a per-template mask of the bits a genome can change (none of them an IO pin-configuration bit) and checks bitstreams against it in ~0.1 ms ([safety checks](../../../docs/guide/safety-checks.md)) |
| `interlock.py` | the safety checks: `firmware_check` (the same rules as the firmware: size, header, output-enable bits of pins 26/35), `client_check` (full decode of the bitstream), `verify_file` (both; what the backends call) |
| `__init__.py` | package description |
