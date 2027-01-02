"""Which design and protocol a reservoir variant belongs to (``design4`` = first night, ``design5`` = networks,
``design6`` = one configurable bitstream).

Why: the runner (``xres.py``) and the analyses work on both generations; they ask here for a variant's signals,
labels, sizes and stream functions instead of importing one design."""

from __future__ import annotations

import design4
import design5
import design6
import frames4
import frames5
import frames6


def get(variant: str):
    """(design module, frames module) of ``variant``."""
    if variant in design6.VARIANTS:
        return design6, frames6
    return (design5, frames5) if variant in design5.VARIANTS else (design4, frames4)


def signals(variant: str) -> list[tuple]:
    """The captured signals: (reservoir or node, name, expression)."""
    return get(variant)[0].signals(variant)


def labels(variant: str) -> list[str]:
    """One label per reservoir / node."""
    return get(variant)[0].labels(variant)


def samples(variant: str) -> int:
    """Captured samples per signal."""
    return get(variant)[0].samples(variant)


def steps(variant: str) -> int:
    """Input steps of one trial."""
    return get(variant)[0].word_bits(variant)


def channels(variant: str) -> int:
    """Input bits per step (1 for the first design)."""
    d = get(variant)[0]
    return d.channels(variant) if d is design5 else 1


def wire_delays(variant: str, lut: float) -> list[tuple]:
    """For the timing simulation, whose wires take no time: the cells that stand in for the long wires of a network
    with matched links (``design5.wire_delays``); the other designs leave their wires out."""
    d = get(variant)[0]
    return d.wire_delays(variant, lut) if d is design5 else []


def input_channel(variant: str, r: int):
    """The input channel that reservoir / node ``r`` reads (None: it has no input of its own)."""
    d = get(variant)[0]
    return d.spec(variant)["nodes"][r]["in"] if d is design5 else 0
