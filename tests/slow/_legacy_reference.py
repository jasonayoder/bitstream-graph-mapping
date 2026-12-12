"""Frozen reference outputs of the legacy research code, for the slow equivalence tests (WORKLOG item 4).

Why: bgm was ported from the legacy research code (`legacy/`, retired 2026-12-11) and the slow tests proved, bit for
bit, that bgm reproduces it — by importing and running the legacy code. To let bgm stand on its own (and `legacy/` be
removed from the main branch), the legacy side of every comparison was run ONCE and its outputs frozen in
`tests/data/legacy_reference.json.gz` (by `tests/data/capture_legacy_reference.py`). The tests now compare bgm with
those frozen outputs; the comparisons themselves are unchanged.

Large structures (tile bits, routing graphs) are stored as SHA-256 digests of a canonical text form; small ones (paths,
genomes, simulated outputs) are stored in full. `canon()` and `digest()` define that canonical form and are used both
when capturing and when testing, so the two sides are normalised identically.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REFERENCE = os.path.join(ROOT, "tests", "data", "legacy_reference.json.gz")


def canon(obj):
    """A canonical, order-independent text form of nested dicts/sets (dict and set order are irrelevant; list and tuple
    order is kept). Why: the original tests compared Python objects with ==; a digest needs one fixed text form."""
    if isinstance(obj, dict):
        return "{" + ", ".join(sorted(f"{canon(k)}: {canon(v)}" for k, v in obj.items())) + "}"
    if isinstance(obj, (set, frozenset)):
        return "set(" + ", ".join(sorted(canon(v) for v in obj)) + ")"
    if isinstance(obj, (list, tuple)):
        return "[" + ", ".join(canon(v) for v in obj) + "]"
    return repr(obj)


def digest(obj) -> str:
    """SHA-256 of canon(obj). Why: lets a 1 MB tile dictionary be compared through a 64-character string."""
    return hashlib.sha256(canon(obj).encode()).hexdigest()


def tiles(ic) -> dict:
    """The four tile dictionaries of an icebox chip — what 'same bitstream' means in these tests."""
    return {
        "logic": dict(ic.logic_tiles),
        "io": dict(ic.io_tiles),
        "ramb": dict(ic.ramb_tiles),
        "ramt": dict(ic.ramt_tiles),
    }


def canonical_graph(seg2net, edges):
    """Routing graph in a canonical form: net ids depend on set order (string hash seed), so nets are named by their
    smallest segment (unchanged from the original equivalence test)."""
    members: dict = {}
    for seg, n in seg2net.items():
        members.setdefault(n, []).append(seg)
    cn = {n: min(v) for n, v in members.items()}
    segs = {seg: cn[n] for seg, n in seg2net.items()}
    edg = {cn[n]: sorted(repr((cn[d], x, y, e)) for d, x, y, e in v) for n, v in edges.items()}
    return segs, edg


def tables_components(dirs, track_src, lcin, mux_bits, clk_pat, sig_tracks, lut_perm, lut_pos, dff_pos) -> dict:
    """The logic-tile tables, normalised exactly as the original test compared them (mux bits as sets, signal tracks as
    ordered lists, the LUT/DFF position functions as full lookup tables)."""
    return {
        "dirs": dict(dirs),
        "track_src": {k: dict(v) for k, v in track_src.items()},
        "lcin": {k: dict(v) for k, v in lcin.items()},
        "mux_bits": {k: set(v) for k, v in mux_bits.items()},
        "clk_pat": clk_pat,
        "sig_tracks": {k: list(v) for k, v in sig_tracks.items()},
        "lut_perm": list(lut_perm),
        "lut_pos": [lut_pos(lc, k) for lc in range(8) for k in range(16)],
        "dff_pos": [dff_pos(lc) for lc in range(8)],
    }


def load() -> dict:
    """The frozen legacy outputs (a dict; see tests/data/capture_legacy_reference.py for its keys)."""
    with gzip.open(REFERENCE, "rt", encoding="utf-8") as f:
        return json.load(f)
