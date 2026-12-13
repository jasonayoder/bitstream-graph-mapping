"""Chip, routing and phenotype layers (milestone M2): bgm.chip / bgm.route / bgm.phenotype reproduce the legacy research
code exactly (slow: builds bitstreams).

The legacy side of every comparison is frozen in tests/data/legacy_reference.json.gz (captured once from `legacy/`,
see tests/slow/_legacy_reference.py), so these tests no longer import the retired code and need no arachne-pnr."""

from __future__ import annotations

import ast
import os
import random
import sys

import pytest

pytestmark = pytest.mark.slow
import bgm.chip.env  # noqa: E402,F401  (puts icebox on sys.path)

pytest.importorskip("icebox")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _legacy_reference import canon, canonical_graph, digest, load, tables_components, tiles  # noqa: E402


@pytest.fixture(scope="module")
def ref():
    """The frozen legacy outputs."""
    return load()


def test_tables_identical(ref):
    """The logic-tile tables (track sources, LC inputs, mux bits, LUT/DFF positions) equal the legacy tables."""
    from bgm.chip.tables import LUT_PERM, dff_pos, lut_pos, tables

    t = tables()
    comps = tables_components(
        t.dirs, t.track_src, t.lcin, t.mux_bits, t.clk_pat, t.sig_tracks, LUT_PERM, lut_pos, dff_pos
    )
    assert {k: digest(v) for k, v in comps.items()} == ref["tables"]


def test_io_template_identical(ref):
    """bgm's shipped IO template equals the one legacy learned with arachne-pnr."""
    from bgm.chip.template import io_template

    assert digest(tiles(io_template())) == ref["io_template"]


def test_routing_graph_identical(ref):
    """The routing graph (segments, nets, edges) equals legacy's, net names normalised."""
    from bgm.route.nets import routing_graph

    assert digest(canonical_graph(*routing_graph())) == ref["routing_graph"]


def _lcs(n, seed):
    rnd = random.Random(seed)
    xs = [x for x in range(1, 25) if x not in (6, 19)]
    return [(rnd.choice(xs), rnd.randint(1, 30), rnd.randrange(8)) for _ in range(n)]


def test_route_to_pin_identical(ref):
    """Routes from random logic cells to pin 27: same path and same resulting bits as legacy."""
    from bgm.chip.env import pin_locations
    from bgm.chip.template import io_template
    from bgm.route.pins import route_to_pin

    pin27 = pin_locations()["27"]
    assert canon(pin27) == ref["pin27"]
    assert [tuple(e["lc"]) for e in ref["route_to_pin"]] == _lcs(6, 1)
    for e in ref["route_to_pin"]:
        a = io_template()
        pa = route_to_pin(a, tuple(e["lc"]), pin27)
        assert canon(pa) == e["path"] and digest(tiles(a)) == e["tiles"], e["lc"]


def test_route_from_pin_identical(ref):
    """Routes from pin 26 to random logic cells: same path and same resulting bits as legacy."""
    from bgm.chip.env import pin_locations
    from bgm.chip.template import io_template
    from bgm.route.pins import route_from_pin

    pin26 = pin_locations()["26"]
    assert canon(pin26) == ref["pin26"]
    assert [tuple(e["lc"]) for e in ref["route_from_pin"]] == _lcs(6, 2)
    for e in ref["route_from_pin"]:
        a = io_template()
        r = route_from_pin(a, pin26, tuple(e["lc"]))
        assert canon(r) == e["path"] and digest(tiles(a)) == e["tiles"], e["lc"]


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


def test_tracer_identical(ref, tmp_path):
    """bgm's bitstream tracer finds the same signal drivers as legacy's on a pin 26 -> LC -> pin 27 wire."""
    from bgm.chip.env import pin_locations
    from bgm.phenotype.pack import read_bin
    from bgm.route.tracer import Tracer

    _, binf = _wire_design(tmp_path)
    rt = read_bin(binf, str(tmp_path))
    new = Tracer(rt)
    px, py, z = pin_locations()["27"]
    wires = [(px, py, f"io_{z}/D_OUT_0")] + [(12, 20, f"lutff_3/in_{k}") for k in range(4)]
    got = [new.driver(*w) for w in wires]
    assert [canon(g) for g in got] == ref["tracer"]
    assert got[0] == (12, 20, 3) and f"io:{pin_locations()['26']}" in got[1:]


def test_interlock_identical(ref, tmp_path):
    """The client bitstream check (safety rule S4) accepts and refuses exactly what legacy's check did: a design that
    drives pin 26 (an RP2350 output) or pin 18 (not on the output allowlist) is refused."""
    from bgm.chip.interlock import firmware_check, verify_file

    _, good = _wire_design(tmp_path, "27")
    io_bits = ast.literal_eval(ref["output_io_bits"])  # output IO bits for pins 26/18, learned by legacy (arachne-pnr)
    assert verify_file(good)[0] and ref["interlock"]["good"]
    for pin in ("26", "18"):
        _, bad = _wire_design(tmp_path, pin, io_bits)
        assert not verify_file(bad)[0] and not ref["interlock"][pin], pin
    assert os.path.getsize(good) == 104090 and firmware_check(open(good, "rb").read())[0]
