# bgm/modes — how a genome becomes a circuit on the FPGA

**What it does.** A mode is a *fabric layout*: a fixed arrangement of simple logic nodes on the chip's grid of logic
tiles, plus a rule for reading a genome as the settings of those nodes. Each node reads a few neighbours (north,
south, east, west, sometimes its own output or a constant 0), computes a small logic function (a look-up table, LUT),
and can optionally be registered (pass through a flip-flop on the clock). A mode does two things with a genome:

- `decode(genome)` → a `Phenotype` (`phenotype/`): the circuit in abstract form, used by the simulator and descriptors;
- `compile(template, genome)` → the chip configuration (the bits) + a *netlist* that the read-back check verifies.

| Mode | Layout | Genome per node |
|---|---|---|
| `twoin` | one 2-input node per tile on a square grid (standard preset `fabric8`: 8×8) | 9 bits (inputs from N/S/E/W) or 11 bits (also own output, constant 0): two input choices, a 4-bit truth table, a register bit |
| `onein` | one 1-input node per tile | 5–6 bits: one input choice, a 2-bit function, register |
| `zigzag` | 4-input nodes, rows offset in a zigzag so every tile is used | 17 bits: a 16-bit truth table, register |
| `alt4` | 4-input nodes on every other logic cell | 17 bits |
| `thompson` | Thompson-style cells (function unit + four output multiplexers), modelled on the Xilinx XC6200 cell of his 1996 experiment | 19 bits per cell |

Options shared by most modes: the output node is fixed or chosen by an extra 8-bit **pin gene**; `clamp_input` makes
the input node simply pass the input through; `no_input` routes no input at all (input-free experiments). All options:
[`configs/README.md#mode`](../../../configs/README.md#mode).

**Why it matters.** Writing nodes directly into the bitstream (no synthesis, no place-and-route) is what lets evolution
explore the real chip, including its analog and timing behaviour. The fixed parts of a layout — the routes to the
pins, wires that cross the chip's RAM columns, the local wiring tables of each node — are computed once and cached as
a **template** (`~/.cache/bgm/templates/`), so compiling a genome only flips a few hundred bits and takes milliseconds.

**How it connects.** Built from the config (`get_mode(name, **params)`); used by the backends (`compile` for
hardware, `decode` for the simulator), by the runner (`genome_length` for the algorithm, `decode` for descriptors) and
by `analysis/`. Uses `chip/` (bit positions, IO template), `route/` (paths, local tracks) and `phenotype/`.

| File | What it does |
|---|---|
| `base.py` | the `Mode` interface (`genome_length`, `decode`, `build_template`, `compile`), the registry (`register`, `get_mode`), the template cache, and `finish_template` (repairs the clock column buffers once and checks no genome needs another repair) |
| `twoin.py` | mode `twoin` and its presets (`fabric8`, full fabric); the Gray-coded output-pin gene |
| `lutgrid.py` | modes `onein`, `zigzag`, `alt4` on one logic island |
| `thompson.py` | mode `thompson` (Thompson-style cells) |
| `__init__.py` | exports `get_mode`, `MODES` |
