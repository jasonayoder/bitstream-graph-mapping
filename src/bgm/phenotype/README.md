# bgm/phenotype — the circuit a genome describes, and its bitstream files

**What it does.** A **phenotype** is the circuit a genome stands for, independent of where it sits on the chip: a list
of nodes, each with its sources (other nodes, the input, or a constant), a truth table and a register flag, plus which
node drives the output. Modes produce it (`decode`); the simulator, the descriptors and the analyses read it. This
package also turns a chip configuration into the files a board loads (`.asc` text → `.bin` bitstream, via IceStorm's
`icepack`), reads them back, and verifies that the bits really implement the intended circuit.

**Why it matters.** The phenotype is the common language between the modes (many layouts) and everything that
reasons about circuits. The read-back verification closes the loop: the configuration is decoded again and every
logic table, register bit and wire driver is compared with what the mode meant — so a routing mistake cannot silently
produce a different circuit on the board.

**How it connects.** `modes/` create phenotypes and configurations; `models/` simulate phenotypes; `backends/` write
`.bin` files with `pack.py`; `verify.py` uses `route/tracer.py` to find which cell drives each wire.

| File | What it does |
|---|---|
| `model.py` | `Node` and `Phenotype`: the abstract circuit (sources, truth table, register, output) |
| `pack.py` | write `.asc` / `.bin` files, read a `.bin` back, and repair/check the clock column buffers (`icebox_colbuf`) |
| `verify.py` | read-back check of a configuration against the netlist returned by a mode's `compile` (LUT bits, register bits, the driver of every LUT input) |
| `probe.py` | a hand-built multi-output test circuit (outputs on pins 27, 18, 9, 19: input, NOT input, input, input one cycle late) for checking multi-output firmware |
| `__init__.py` | package description |
