"""Verification of a configuration against the netlist a mode's ``compile`` returned (read-back check).

For every LC of the netlist: LUT truth table and DFF flag as decoded from the configuration, and for every LUT pin
the driver found by the net tracer (following active switches through spans). ``_outputs`` maps IO cells
(``"io:(x, y, z)"``) to the LC that must drive their D_OUT_0.
"""

from __future__ import annotations

import ast

from bgm.chip.env import icebox
from bgm.route.tracer import Tracer


def lut_of(ic, x, y, lc) -> int:
    return int("".join(reversed(icebox.get_lutff_lut_bits(ic.logic_tiles[(x, y)], lc))), 2)


def dff_of(ic, x, y, lc) -> bool:
    return icebox.get_lutff_seq_bits(ic.logic_tiles[(x, y)], lc)[1] == "1"


def verify_netlist(ic, netlist: dict) -> list:
    """Returns a list of mismatches (empty = OK)."""
    tr = Tracer(ic)
    bad = []
    for key, want in netlist.items():
        if key == "_outputs":
            continue
        x, y, lc = key
        if want.get("lut") is not None and lut_of(ic, x, y, lc) != want["lut"]:
            bad.append((key, "lut", lut_of(ic, x, y, lc), want["lut"]))
        if dff_of(ic, x, y, lc) != want["dff"]:
            bad.append((key, "dff"))
        for p, exp in want["pins"].items():
            got = tr.driver(x, y, f"lutff_{lc}/in_{p}")
            if got != exp:
                bad.append((key, f"in_{p}", got, exp))
    for io, exp in netlist.get("_outputs", {}).items():
        px, py, z = ast.literal_eval(io[3:])
        got = tr.driver(px, py, f"io_{z}/D_OUT_0")
        if got != exp:
            bad.append((io, "D_OUT_0", got, exp))
    return bad
