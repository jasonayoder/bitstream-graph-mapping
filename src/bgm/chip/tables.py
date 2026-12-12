"""Logic-tile tables: where, inside one logic tile, each configurable connection and function bit sits.

A logic tile of the iCE40 holds 8 logic cells (LCs), each a 4-input look-up table (LUT, a programmable truth
table) with an optional flip-flop, plus *local tracks* (short wires inside the tile) and multiplexers that choose
what each track and each LUT input is connected to. These tables, derived once from the IceStorm database, tell
the modes which bits to set to wire a node's inputs and to write its truth table. They were ported from the legacy
``graph_asc.py`` and verified identical (tests/slow).

- ``dirs``: neighbour direction name → (dx, dy) of the tile whose LC output it carries
- ``track_src[track][(dx, dy, lc)]``: bit pattern selecting that LC output onto a local track
- ``lcin[(lc, k)][track]``: bit pattern connecting a local track to LUT input k of LC lc
- ``mux_bits[name]``: all bits of a multiplexer (to clear it); ``clk_pat``: the global clock network → the tile's
  flip-flop clock
- ``sig_tracks[(dx, dy, lc)]``: the local tracks able to carry that signal"""

from __future__ import annotations

import functools
import re
from collections import defaultdict
from dataclasses import dataclass

from bgm.chip.env import BIT, empty_chip, icebox

# The 16 truth-table bits of a LUT are not stored in order: LUT_PERM[k] is where bit k sits in the LC's two rows.
LUT_PERM = [4, 14, 15, 5, 6, 16, 17, 7, 3, 13, 12, 2, 1, 11, 10, 0]


def lut_pos(lc: int, k: int) -> tuple[int, int]:
    """(row, col) of truth-table bit k of logic cell lc."""
    b = LUT_PERM[k]
    return 2 * lc + b // 10, 36 + b % 10


def dff_pos(lc: int) -> tuple[int, int]:
    """(row, col) of the DFF-enable bit of logic cell lc."""
    return 2 * lc, 45


def pattern(entry) -> list[tuple[int, int, str]]:
    """An IceStorm database entry's bit list (e.g. ``['!B12[3]', 'B13[3]']``) as (row, column, value) triples."""
    return [(int(m.group(2)), int(m.group(3)), "0" if m.group(1) else "1") for m in (BIT.match(b) for b in entry[0])]


@dataclass(frozen=True)
class Tables:
    """The logic-tile tables (fields described in the module docstring); built once by ``tables()``."""

    dirs: dict
    track_src: dict
    lcin: dict
    mux_bits: dict
    clk_pat: list
    sig_tracks: dict


@functools.cache
def tables() -> Tables:
    """Build the logic-tile tables from the IceStorm database (cached: computed once per process)."""
    db = icebox.logictile_5k_db
    ic = empty_chip()
    dirs: dict[str, tuple[int, int]] = {}
    for e in db:
        if e[1] == "buffer" and e[2].startswith("neigh_op_") and e[2].endswith("_0"):
            d = e[2][len("neigh_op_") : -2]
            if d in dirs:
                continue
            src = [s for s in ic.expand_net((10, 10, e[2])) if s[2] == "lutff_0/out"]
            dirs[d] = (src[0][0] - 10, src[0][1] - 10)
    track_src: dict = defaultdict(dict)
    lcin: dict = defaultdict(dict)
    mux_bits: dict = defaultdict(set)
    clk_pat = None
    for e in db:
        if e[1] != "buffer":
            continue
        s, d = e[2], e[3]
        if d.startswith("local_g"):
            mux_bits[d] |= {(r, c) for r, c, _ in pattern(e)}
            m = re.match(r"lutff_(\d)/out$", s)
            if m:
                track_src[d][(0, 0, int(m.group(1)))] = pattern(e)
            m = re.match(r"neigh_op_(\w+)_(\d)$", s)
            if m:
                dx, dy = dirs[m.group(1)]
                track_src[d][(dx, dy, int(m.group(2)))] = pattern(e)
        m = re.match(r"lutff_(\d)/in_(\d)$", d)
        if m:
            mux_bits[d] |= {(r, c) for r, c, _ in pattern(e)}
            if s.startswith("local_g"):
                lcin[(int(m.group(1)), int(m.group(2)))][s] = pattern(e)
        if s == "glb_netwk_4" and d == "lutff_global/clk":
            clk_pat = pattern(e)
    for e in db:  # the LUT-cascade bits share LC input 2; keep them cleared
        if e[1] == "buffer" and e[2].endswith("/lout"):
            m = re.match(r"lutff_(\d)/in_(\d)$", e[3])
            if m:
                mux_bits[e[3]] |= {(r, c) for r, c, _ in pattern(e)}
    sig_tracks: dict = defaultdict(list)
    for t, srcs in track_src.items():
        for sig in srcs:
            sig_tracks[sig].append(t)
    return Tables(dict(dirs), dict(track_src), dict(lcin), dict(mux_bits), clk_pat, dict(sig_tracks))
