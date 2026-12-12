# bgm/route — connecting logic cells to each other and to the pins

**What it does.** On an FPGA, signals travel through a fixed network of wires (local tracks inside a tile, "span"
wires across several tiles, IO wires to the pins) joined by configurable switches. Routing means choosing which
switches to turn on so that a signal gets from one place to another *without* touching anything else. This package
builds that wire network from the IceStorm chip database and finds routes for the fixed parts of every mode's
template: input pin 26 → the input node, the output node → pin 27, wires that cross the chip's RAM columns, and the
local track assignment inside each tile.

**Why it matters.** A route that accidentally connects to another wire (collateral) would change the circuit or put
two drivers on one wire. All routes here are collateral-free and deterministic (the same on every computer and
Python run), and were verified bit for bit against the hardware-proven research code.

**How it connects.** Used by `modes/` when building templates (once; results are cached); `tracer.py` is used by the
read-back check (`phenotype/verify.py`) and by the safety interlock tests. Builds on `chip/`.

| File | What it does |
|---|---|
| `nets.py` | the chip-wide routing graph, which nets a configuration drives, contention (two drivers on one net), net ids; the cache folder |
| `pins.py` | collateral-free routes from a logic cell to an output pin and from an input pin to a logic cell |
| `pathfinder.py` | PathFinder, a congestion-negotiating router over span wires, for the fixed template paths (e.g. RAM-column crossings) |
| `local.py` | exact assignment of local tracks inside one logic tile (backtracking search) |
| `tracer.py` | follows the *active* switches backwards from a wire to the logic cell or IO pin that drives it |
| `__init__.py` | package description |
