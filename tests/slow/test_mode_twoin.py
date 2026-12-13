"""Fabric modes (milestone M3): mode twoin - equivalence with the legacy pilot (tone/fabric.py, hardware-proven; frozen
outputs in tests/data/legacy_reference.json.gz), read-back verification of every variant (tracer + LUT/DFF, firmware
interlock and client verifier S3/S4, no wire with two drivers), deterministic templates."""

from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile

import pytest

import bgm.chip.env  # noqa: F401  (puts icebox on sys.path)

pytestmark = pytest.mark.slow
pytest.importorskip("icebox")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _legacy_reference import canon, digest, load, tiles  # noqa: E402

VARIANTS = {
    "fabric8": dict(preset="fabric8"),
    "fabric8_own0_pin": dict(preset="fabric8", inputs="news_own_zero", output="pin_gene"),
    "full": dict(),
    "full_own0": dict(inputs="news_own_zero"),
}


def _tiles(ic):
    return (dict(ic.logic_tiles), dict(ic.io_tiles), dict(ic.ramb_tiles), dict(ic.ramt_tiles))


def test_fabric8_equals_legacy():
    """Mode twoin with preset fabric8 builds the same template, the same delay-line reference and the same bitstreams
    as the hardware-proven legacy pilot (tone/fabric.py), and the model gives the same outputs — against frozen legacy
    outputs (tests/data/legacy_reference.json.gz)."""
    from bgm.models.step import simulate
    from bgm.modes import get_mode
    from bgm.tasks import get_task
    from bgm.tasks.references import reference

    ref = load()["fabric8"]
    m = get_mode("twoin", preset="fabric8")
    tm = m.template(log=lambda s: None, rebuild=True)
    assert digest(tiles(tm["ic"])) == ref["tiles"] and digest(tm["combos"]) == ref["combos"]
    assert canon(tm["in_k"]) == ref["in_k"]
    assert reference(get_task("delay-line", d=8), m) == ref["delay_reference"]
    bits = ref["bits"]
    for e in ref["genomes"]:
        g = e["genome"]
        assert digest(tiles(m.compile(tm, g)[0])) == e["tiles"]
        r = simulate(m.decode(g), bits, settle_iters=400)
        if e["converged"]:
            assert r.outputs["out"] == e["out"]


@pytest.mark.parametrize("variant", list(VARIANTS))
def test_variant_builds_verify(variant, tmp_path):
    from bgm.chip.interlock import verify_file
    from bgm.modes import get_mode
    from bgm.phenotype.pack import read_bin, write_bin
    from bgm.phenotype.verify import verify_netlist
    from bgm.route.nets import contention

    m = get_mode("twoin", **VARIANTS[variant])
    tm = m.template(log=lambda s: None)
    rnd = random.Random(7)
    genomes = [m.random_genome(rnd) for _ in range(3)] + [m.constant_genome(1)]
    for i, g in enumerate(genomes):
        ic, net = m.compile(tm, g)
        b = write_bin(ic, str(tmp_path / f"g{i}"))
        rt = read_bin(b, str(tmp_path))
        assert verify_netlist(rt, net) == []
        assert verify_file(b) == (True, "ok")
        assert not contention(rt)


def test_pin_gene_routes_all_verify(tmp_path):
    """Every output candidate of the pin gene (63 nodes) drives pin 27 through its own route."""
    from bgm.modes import get_mode
    from bgm.phenotype.pack import read_bin, write_bin
    from bgm.phenotype.verify import verify_netlist

    m = get_mode("twoin", **VARIANTS["fabric8_own0_pin"])
    tm = m.template(log=lambda s: None)
    rnd = random.Random(2)
    base = m.random_genome(rnd)[:-8]
    seen = set()
    for code in range(256):
        gene = [(code >> (7 - i)) & 1 for i in range(8)]
        node = m.pin_node(gene)
        if node in seen:
            continue
        seen.add(node)
        ic, net = m.compile(tm, base + gene)
        rt = read_bin(write_bin(ic, str(tmp_path / "p")), str(tmp_path))
        assert verify_netlist(rt, net) == [], node
    assert len(seen) == 63


def test_full_template_deterministic():
    """Crossing routes do not depend on the string hash seed (legacy did)."""
    code = (
        "import hashlib, pickle; from bgm.modes import get_mode; m = get_mode('twoin');"
        "t = m.build_template(log=lambda s: None);"
        "blob = pickle.dumps((sorted(t['fixed'].items()), sorted(t['ic'].logic_tiles.items())));"
        "print(hashlib.sha256(blob).hexdigest())"
    )
    outs = set()
    for seed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        with tempfile.TemporaryDirectory() as td:
            env["BGM_CACHE"] = td
            outs.add(
                subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True).stdout
            )
    assert len(outs) == 1
