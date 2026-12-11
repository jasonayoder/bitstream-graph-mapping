"""M2: bgm.chip / bgm.route / bgm.phenotype reproduce the legacy research code exactly (slow: builds bitstreams)."""

from __future__ import annotations

import copy
import importlib
import os
import random
import shutil
import sys

import pytest

pytestmark = pytest.mark.slow
import bgm.chip.env  # noqa: E402,F401  (puts icebox on sys.path)

# the legacy side of these comparisons derives its IO settings from an arachne-pnr reference design
needs_arachne = pytest.mark.skipif(shutil.which("arachne-pnr") is None, reason="legacy reference needs arachne-pnr")

pytest.importorskip("icebox")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="module")
def legacy():
    """Legacy modules (they chdir on import: restore the cwd afterwards)."""
    cwd = os.getcwd()
    for p in (os.path.join(ROOT, "legacy", "tone"), os.path.join(ROOT, "legacy")):
        if p not in sys.path:
            sys.path.insert(0, p)
    try:
        mods = {n: importlib.import_module(n) for n in ("graph_asc", "span_route", "designs", "tone_client")}
        mods["twoin_check"] = importlib.import_module("twoin_check")
    finally:
        os.chdir(cwd)
    return mods


def _legacy_template(D, tries=4):
    """Legacy tone_template; its IO learner runs arachne-pnr, which segfaults intermittently (bgm ships the bits)."""
    for i in range(tries):
        try:
            return D.tone_template(D.learn_input_io_bits())
        except RuntimeError as e:
            if "Segmentation fault" not in str(e) or i == tries - 1:
                raise


def _tiles(ic):
    return {
        "logic": dict(ic.logic_tiles),
        "io": dict(ic.io_tiles),
        "ramb": dict(ic.ramb_tiles),
        "ramt": dict(ic.ramt_tiles),
    }


def test_tables_identical(legacy):
    from bgm.chip.tables import LUT_PERM, dff_pos, lut_pos, tables

    G, t = legacy["graph_asc"], tables()
    assert dict(t.dirs) == dict(G.DIRS)
    assert {k: dict(v) for k, v in t.track_src.items()} == {k: dict(v) for k, v in G.TRACK_SRC.items()}
    assert {k: dict(v) for k, v in t.lcin.items()} == {k: dict(v) for k, v in G.LCIN.items()}
    assert {k: set(v) for k, v in t.mux_bits.items()} == {k: set(v) for k, v in G.MUX_BITS.items()}
    assert t.clk_pat == G.CLK_PAT
    assert {k: list(v) for k, v in t.sig_tracks.items()} == {k: list(v) for k, v in G.SIG_TRACKS.items()}
    assert list(LUT_PERM) == G.LUT_PERM
    assert all(lut_pos(lc, k) == G.lut_pos(lc, k) for lc in range(8) for k in range(16))
    assert all(dff_pos(lc) == G.dff_pos(lc) for lc in range(8))


@needs_arachne
def test_io_template_identical(legacy):
    from bgm.chip.template import io_template

    D = legacy["designs"]
    assert _tiles(io_template()) == _tiles(_legacy_template(D))


def _canonical_graph(seg2net, edges):
    """Net ids depend on set order (string hash seed): compare nets by their smallest segment instead."""
    members: dict = {}
    for seg, n in seg2net.items():
        members.setdefault(n, []).append(seg)
    canon = {n: min(v) for n, v in members.items()}
    segs = {seg: canon[n] for seg, n in seg2net.items()}
    edg = {canon[n]: sorted(repr((canon[d], x, y, e)) for d, x, y, e in v) for n, v in edges.items()}
    return segs, edg


def test_routing_graph_identical(legacy):
    from bgm.route.nets import routing_graph

    S = legacy["span_route"]
    assert _canonical_graph(*routing_graph()) == _canonical_graph(S.SEG2NET, S.EDGES)


def _lcs(n, seed):
    rnd = random.Random(seed)
    xs = [x for x in range(1, 25) if x not in (6, 19)]
    return [(rnd.choice(xs), rnd.randint(1, 30), rnd.randrange(8)) for _ in range(n)]


@needs_arachne
def test_route_to_pin_identical(legacy):
    from bgm.chip.env import pin_locations
    from bgm.chip.template import io_template
    from bgm.route.pins import route_to_pin

    S, D = legacy["span_route"], legacy["designs"]
    pin27 = pin_locations()["27"]
    assert pin27 == S.PIN_LOC["27"]
    for lc in _lcs(6, 1):
        a, b = io_template(), _legacy_template(D)
        pa, pb = route_to_pin(a, lc, pin27), S.route_to_pin(b, lc, pin27)
        assert pa == pb and _tiles(a) == _tiles(b), lc


@needs_arachne
def test_route_from_pin_identical(legacy):
    from bgm.chip.env import pin_locations
    from bgm.chip.template import io_template
    from bgm.route.pins import route_from_pin

    D = legacy["designs"]
    pin26 = pin_locations()["26"]
    assert pin26 == D.IN_LOC
    for lc in _lcs(6, 2):
        a, b = io_template(), _legacy_template(D)
        assert route_from_pin(a, pin26, lc) == D.route_from_pin(b, pin26, lc), lc
        assert _tiles(a) == _tiles(b)


def _wire_design(tmp_path, out_pin="27", io_bits=None):
    """pin 26 -> LC (identity LUT) -> pin out_pin, built with bgm only."""
    from bgm.chip.env import pin_locations, set_pattern, tile_dict
    from bgm.chip.tables import lut_pos
    from bgm.chip.template import io_template
    from bgm.phenotype.pack import write_bin
    from bgm.route.pins import route_from_pin, route_to_pin

    pins = pin_locations()
    ic, lc = io_template(), (12, 20, 3)
    k, _ = route_from_pin(ic, pins["26"], lc)
    for t, pattern, _label in (io_bits or {}).get(out_pin, ()):  # output driver config (pin 27: in the template)
        ic.io_tiles[t] = set_pattern(ic.io_tiles[t], pattern)
    route_to_pin(ic, lc, pins[out_pin])
    d = tile_dict(ic, 12, 20)
    d[(12, 20)] = set_pattern(
        d[(12, 20)], [f"B{lut_pos(3, i)[0]}[{lut_pos(3, i)[1]}]" for i in range(16) if (i >> k) & 1]
    )
    return ic, write_bin(ic, str(tmp_path / f"wire_{out_pin}"))


def test_tracer_identical(legacy, tmp_path):
    from bgm.chip.env import pin_locations
    from bgm.phenotype.pack import read_bin
    from bgm.route.tracer import Tracer

    _, binf = _wire_design(tmp_path)
    rt = read_bin(binf, str(tmp_path))
    new, old = Tracer(rt), legacy["twoin_check"].Tracer(copy.deepcopy(rt))
    px, py, z = pin_locations()["27"]
    wires = [(px, py, f"io_{z}/D_OUT_0")] + [(12, 20, f"lutff_3/in_{k}") for k in range(4)]
    got = [new.driver(*w) for w in wires]
    assert got == [old.driver(*w) for w in wires]
    assert got[0] == (12, 20, 3) and f"io:{pin_locations()['26']}" in got[1:]


@needs_arachne
def test_interlock_identical(legacy, tmp_path):
    from bgm.chip.interlock import firmware_check, verify_file

    _, good = _wire_design(tmp_path, "27")
    S = legacy["span_route"]
    for i in range(4):  # arachne-pnr segfaults intermittently
        try:
            io_bits = S.learn_output_io_bits(["26", "18"])
            break
        except RuntimeError:
            if i == 3:
                raise
    check = legacy["tone_client"].client_check_tone
    assert verify_file(good)[0] and check(good)[0]
    # pin 26 is driven by the RP2350 (must never be an FPGA output); pin 18 is not on the output allowlist
    for pin in ("26", "18"):
        _, bad = _wire_design(tmp_path, pin, io_bits)
        assert not verify_file(bad)[0] and not check(bad)[0], pin
    assert os.path.getsize(good) == 104090 and firmware_check(open(good, "rb").read())[0]
