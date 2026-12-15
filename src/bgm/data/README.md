# bgm/data — fixed chip data shipped with the package

**What lives here.** Small JSON files that describe fixed facts about the board's FPGA, installed together with the
Python code (declared in `pyproject.toml`). They were derived once from the iCE40 tool chain and the hardware-proven
research code, and are read at run time — so bgm needs no place-and-route tool to build bitstreams.

| File | What it is | Used by |
|---|---|---|
| `io_template.json` | the configuration bits of the IO cells every design shares: the clock from pin 35 onto a global network, input pin 26, output pin 27 | `chip/template.py` |
| `io_outputs.json` | the IO bits that make other pins outputs (for multi-output designs) | `chip/template.py` |
| `bram_layout.json` | where the 30 block RAMs' contents and the checksum sit in every UP5K bitstream, and the command bytes around them (derived with IceStorm by `timing/bram/bram_layout.py --write`) | `chip/bram.py`, and the firmware's `bram_layout.h` (generated from it) |
| `interlock.json` | the bitstream positions that would make FPGA pins 26 or 35 outputs, plus the expected header and size — the safety interlock's rule data | `chip/interlock.py`, and the firmware's `interlock.h` (generated from it) |

**Why it matters.** The interlock data must be identical on the PC and in the firmware; keeping one source file here
(the firmware's header is generated from it) guarantees that.
