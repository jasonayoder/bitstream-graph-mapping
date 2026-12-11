"""M3: modes thompson (equal to the hardware-proven legacy stage-7 template), onein, zigzag, alt4 (read-back
verification, S3/S4, contention, delay-line reference in the model)."""

from __future__ import annotations

import importlib
import os
import pickle
import random
import sys

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
pytest.importorskip("icebox")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEGACY_TH = os.path.join(ROOT, "build", "thompson", "template.pkl")

GRID = {
    "onein": ("onein", {}),
    "onein_own0_pin": ("onein", dict(inputs="news_own_zero", output="pin_gene")),
    "zigzag": ("zigzag", {}),
    "zigzag_island": ("zigzag", dict(W=11, H=30, x0=8, y0=1, in_node=(0, 29), out_node=(10, 29), clamp_input=False)),
    "alt4": ("alt4", {}),
    "alt4_l2": ("alt4", dict(layer=2)),
    "thompson": ("thompson", {}),
}


def _tiles(ic):
    return (dict(ic.logic_tiles), dict(ic.io_tiles), dict(ic.ramb_tiles), dict(ic.ramt_tiles))


@pytest.mark.skipif(not os.path.exists(LEGACY_TH), reason="legacy Thompson template not built")
def test_thompson_equals_legacy():
    cwd = os.getcwd()
    for p in (os.path.join(ROOT, "legacy", "tone"), os.path.join(ROOT, "legacy")):
        if p not in sys.path:
            sys.path.insert(0, p)
    try:
        T = importlib.import_module("thompson")
    finally:
        os.chdir(cwd)
    from bgm.models.step import simulate
    from bgm.modes import get_mode

    cfg, leg = T.Config(), pickle.load(open(LEGACY_TH, "rb"))["tmpl"]
    m = get_mode("thompson")
    tm = m.template(log=lambda s: None, rebuild=True)
    assert _tiles(tm["ic"]) == _tiles(leg["ic"]) and tm["routing"] == leg["routing"]
    assert m.wire_genome() == T.wire_genome(cfg) and m.constant_genome(0) == T.const_genome(cfg, 0)
    rnd = random.Random(5)
    tone = [(t // 5) % 2 for t in range(200)]
    for i in range(6):
        g, clocked = T.random_genome(cfg, rnd), i % 2 == 0
        assert _tiles(m.compile(tm, g, clocked)[0]) == _tiles(T.apply_genome(leg, cfg, g, clocked)[0])
        lt, lc = T.simulate_cells(cfg, g, tone, clocked, settle_iters=200)
        r = simulate(m.decode(g, clocked), tone, settle_iters=200, sample="before_edge")
        if lc and r.converged:
            assert lt == r.outputs["out"]


@pytest.mark.parametrize("variant", list(GRID))
def test_grid_modes_verify(variant, tmp_path):
    from bgm.backends import get_backend
    from bgm.chip.interlock import verify_file
    from bgm.modes import get_mode
    from bgm.phenotype.pack import read_bin, write_bin
    from bgm.phenotype.verify import verify_netlist
    from bgm.route.nets import contention
    from bgm.tasks import get_task
    from bgm.tasks.references import reference

    name, opts = GRID[variant]
    m = get_mode(name, **opts)
    tm = m.template(log=lambda s: None)
    rnd = random.Random(9)
    for i, g in enumerate([m.constant_genome(1)] + [m.random_genome(rnd) for _ in range(3)]):
        for clocked in (True, False):
            ic, net = m.compile(tm, g, clocked)
            b = write_bin(ic, str(tmp_path / f"g{i}{int(clocked)}"))
            rt = read_bin(b, str(tmp_path))
            assert verify_netlist(rt, net) == []
            assert verify_file(b) == (True, "ok")
            assert not contention(rt)
    task = get_task("delay-line", d=8)
    ref = reference(task, m)
    if ref is not None:
        eps = task.episodes("heldout")
        assert task.score(eps, get_backend("sim", mode=m).evaluate([ref], eps)[0].outs).fitness == 1.0
