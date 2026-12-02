"""IO template shared by all fabric modes: clock (pin 35) -> glb_netwk_4, input pin 26, output pin 27."""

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
    return copy.deepcopy(ic)
