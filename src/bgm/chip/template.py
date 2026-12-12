"""The IO template shared by all fabric modes: the configuration bits every design starts from.

Every circuit needs the same connections to the outside world: the clock from FPGA pin 35 onto a global clock
network (``glb_netwk_4``), the input from pin 26, and the output to pin 27. These IO-cell bits are stored in
``data/io_template.json`` (learned once with a place-and-route tool and verified identical to the legacy
template), so bgm needs no such tool at run time. ``configure_output`` adds further output pins for multi-output
designs."""

from __future__ import annotations

import copy
import json
from importlib import resources

from bgm.chip.env import new_chip


def io_template():
    """Fresh iceconfig with only the IO template bits set (verified identical to legacy tone_template)."""
    data = json.loads(resources.files("bgm.data").joinpath("io_template.json").read_text())
    ic = new_chip()
    for key, rows in data["io_tiles"].items():
        x, y = map(int, key.split(","))
        ic.io_tiles[(x, y)] = list(rows)
    return ic


def copy_chip(ic):
    """An independent copy of a configuration (so a template can be reused for many genomes)."""
    return copy.deepcopy(ic)


def output_io_bits() -> dict:
    """FPGA pin -> [(io tile, bit pattern, label)] that configure the IO cell as an output (pins of stream2)."""
    import json
    import os

    with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "io_outputs.json")) as f:
        return {p: [(tuple(t), list(pat), lab) for t, pat, lab in v] for p, v in json.load(f)["pins"].items()}


def configure_output(ic, pin: str) -> None:
    """Enable FPGA ``pin`` as an output (never 26 or 35: refused)."""
    from bgm.chip.env import RP2350_DRIVEN_PINS, set_pattern

    if str(pin) in RP2350_DRIVEN_PINS:
        raise ValueError(f"pin {pin} is driven by the RP2350: never an FPGA output")
    for t, pattern, _label in output_io_bits()[str(pin)]:
        ic.io_tiles[t] = set_pattern(ic.io_tiles[t], pattern)
