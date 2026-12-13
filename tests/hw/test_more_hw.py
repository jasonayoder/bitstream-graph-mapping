"""More hardware stages H8–H14 (marker hw), rollout 2026-12-03; tests/hw/README.md describes each. Board(s) via
BGM_HW_SERIAL (and BGM_HW_SERIAL2 for the pool).

H8  full-fabric twoin (22 x 30, RAM-column span crossings, both directions): flood genomes (every node copies the
    neighbour towards the input; registered = exact delay = BFS distance) and constants equal the model bit for bit
H9  thompson mode on the clocked-digital-stream state: wire / constants / random genomes equal the model (converged
    ones)
H10 pin gene: all 63 output routes (flood genome, output = x(t)) drive pin 27
H11 tone-analog task through the runner on hardware (2 generations, thompson mode, timed-analog-measurement backend)
H12 pool of two boards: the same genomes give identical outputs on both
H13 checkpoint/resume of a hardware run
H14 MAP-Elites on hardware (3 iterations)
"""

from __future__ import annotations

import os
import random
import subprocess
from collections import deque

import pytest
import yaml

pytestmark = pytest.mark.hw
SERIAL = os.environ.get("BGM_HW_SERIAL")
SERIAL2 = os.environ.get("BGM_HW_SERIAL2")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if not SERIAL:
    pytest.skip("set BGM_HW_SERIAL to run hardware stages", allow_module_level=True)


def health(s=None):
    r = subprocess.run(
        [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), s or SERIAL],
        capture_output=True,
        text=True,
    )
    return "1/1 evaluations passed" in r.stdout


def board(mode, genomes, stim, serials=None):
    from bgm.backends import get_backend

    be = get_backend("clocked-digital-stream", mode=mode, serials=serials or [SERIAL], health_check=False, workers=2)
    try:
        return be.evaluate(genomes, stim)
    finally:
        be.close()


def flood_genome(m, reg=0):
    """twoin: BFS tree from the input node; every node reads the face towards its parent (input node: input face)."""
    from bgm.modes.twoin import BUF, DV

    parent, q = {m.in_node: None}, deque([m.in_node])
    while q:
        p = q.popleft()
        for d, (du, dv) in DV.items():
            n = (p[0] + du, p[1] + dv)
            if 0 <= n[0] < m.W and 0 <= n[1] < m.H and n not in parent:
                parent[n] = (p, {"N": "S", "S": "N", "E": "W", "W": "E"}[d])
                q.append(n)
    nodes = {}
    for p, par in parent.items():
        face = m.input_face() if par is None else par[1]
        nodes[p] = {"A": m.code(face), "B": m.code(face), "f": BUF, "reg": reg}
    return m.encode_nodes(nodes, [0] * 8 if m.output == "pin_gene" else None), parent


def dist(parent, n):
    k = 0
    while parent[n] is not None:
        n, k = parent[n][0], k + 1
    return k


def stream_bits(n=512, seed=1):
    from bgm.tasks.base import Episode

    rnd = random.Random(seed)
    x = [rnd.randint(0, 1) for _ in range(n)]
    return [Episode(x, x, [True] * n)], x


@pytest.mark.parametrize("out_x", [18, 3, 22])
def test_h8_full_fabric(out_x):
    from bgm.models.step import simulate
    from bgm.modes import get_mode
    from bgm.modes.twoin import COLS

    m = get_mode("twoin", out_node=(COLS.index(out_x), 29))
    g0, parent = flood_genome(m, 0)
    g1, _ = flood_genome(m, 1)
    eps, x = stream_bits()
    outs = board(m, [g0, g1, m.constant_genome(0), m.constant_genome(1)], eps)
    k = dist(parent, m.out_node)
    assert outs[0].outs == x  # combinational copy through k nodes
    assert outs[1].outs == [0] * k + x[: len(x) - k]  # k + 1 registers incl. the input node: x(t - k)
    assert outs[2].outs == [0] * len(x) and outs[3].outs == [1] * len(x)
    for g, e in zip([g0, g1], outs):
        assert e.outs == simulate(m.decode(g), x).outputs["out"]
    assert health()


def test_h9_thompson_on_stream():
    from bgm.models.step import simulate
    from bgm.modes import get_mode

    m = get_mode("thompson")
    rnd = random.Random(9)
    gs = [
        m.wire_genome(),
        m.wire_genome(invert_func=True),
        m.wire_genome(reg=True),
        m.constant_genome(0),
        m.constant_genome(1),
    ] + [m.random_genome(rnd) for _ in range(10)]
    eps, x = stream_bits()
    outs = board(m, gs, eps)
    compared = 0
    for g, e in zip(gs, outs):
        r = simulate(m.decode(g), x, settle_iters=100)
        if r.converged:
            assert e.outs == r.outputs["out"]
            compared += 1
    assert compared >= 5 and outs[0].outs == x and outs[1].outs == [1 - b for b in x]
    assert health()


def test_h10_pin_gene_all_routes():
    from bgm.modes import get_mode

    m = get_mode("twoin", preset="fabric8", output="pin_gene")
    base, _ = flood_genome(m, 0)
    base = base[:-8]
    seen, genes = set(), []
    for code in range(256):
        gene = [(code >> (7 - i)) & 1 for i in range(8)]
        node = m.pin_node(gene)
        if node not in seen:
            seen.add(node)
            genes.append(gene)
    eps, x = stream_bits(256)
    outs = board(m, [base + g for g in genes], eps)
    bad = [m.pin_node(g) for g, e in zip(genes, outs) if e.outs != x]
    assert len(genes) == 63 and bad == []
    assert health()


def _cfg(tmp_path, d):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(d))
    return str(p)


def test_h11_tone_analog_runner(tmp_path):
    from bgm.config import load_config
    from bgm.scheduler import Runner

    c = {
        "name": "hw-h11",
        "seed": 1,
        "mode": {"name": "thompson"},
        "task": {"name": "tone-analog", "params": {"blocks": 1}},
        "algorithm": {"name": "thompson_ga", "params": {"pop": 6}},
        "backend": {"name": "timed-analog-measurement", "params": {"workers": 2}},
        "boards": {"serials": [SERIAL]},
        "budget": {"generations": 2},
        "validate_every": 0,
        "recorder": {"root": str(tmp_path)},
    }
    s = Runner.start(load_config(_cfg(tmp_path, c)), log=print).run()
    assert s["generations"] == 2 and s["health"] == {SERIAL: True}


@pytest.mark.skipif(not SERIAL2, reason="needs BGM_HW_SERIAL2")
def test_h12_pool_two_boards():
    from bgm.modes import get_mode

    m = get_mode("twoin", preset="fabric8")
    rnd = random.Random(12)
    gs = [m.random_genome(rnd) for _ in range(4)]
    eps, _ = stream_bits(256)
    outs = board(m, gs + gs, eps, serials=[SERIAL, SERIAL2])  # round robin: each genome once per board
    assert [e.info["serial"] for e in outs] == [SERIAL, SERIAL2] * 4
    same = [outs[i].outs == outs[i + 4].outs for i in range(4)]
    assert sum(same) >= 3  # oscillating loops may differ between boards; registered/loop-free must not
    assert health(SERIAL) and health(SERIAL2)


def test_h13_resume_on_hardware(tmp_path):
    from bgm.config import load_config
    from bgm.scheduler import Runner

    c = {
        "name": "hw-h13",
        "seed": 2,
        "mode": {"name": "twoin", "params": {"preset": "fabric8"}},
        "task": {"name": "delay-line", "params": {"d": 2, "train_episodes": 2, "cycles": 64}},
        "algorithm": {"name": "thompson_ga", "params": {"pop": 6}},
        "backend": {"name": "clocked-digital-stream", "params": {"workers": 2}},
        "boards": {"serials": [SERIAL]},
        "budget": {"generations": 1},
        "validate_every": 0,
        "recorder": {"root": str(tmp_path)},
    }
    r = Runner.start(load_config(_cfg(tmp_path, c)), log=print)
    r.run()
    p = os.path.join(r.rec.path, "config.yaml")
    d = yaml.safe_load(open(p))
    d["budget"]["generations"] = 2
    yaml.safe_dump(d, open(p, "w"))
    s = Runner.resume(r.rec.path, log=print).run()
    assert s["generations"] == 2 and s["evaluations"] == 12 and s["health"] == {SERIAL: True}


def test_h14_map_elites_on_hardware(tmp_path):
    from bgm.config import load_config
    from bgm.scheduler import Runner

    c = {
        "name": "hw-h14",
        "seed": 3,
        "mode": {"name": "twoin", "params": {"preset": "fabric8"}},
        "task": {"name": "delay-line", "params": {"d": 2, "train_episodes": 2, "cycles": 64}},
        "algorithm": {"name": "map_elites", "params": {"dims": [4, 4], "batch_size": 8}},
        "descriptors": ["registered_fraction", "toggle_rate"],
        "seed_references": True,
        "backend": {"name": "clocked-digital-stream", "params": {"workers": 2}},
        "boards": {"serials": [SERIAL]},
        "budget": {"generations": 3},
        "validate_every": 0,
        "recorder": {"root": str(tmp_path)},
    }
    r = Runner.start(load_config(_cfg(tmp_path, c)), log=print)
    s = r.run()
    assert s["evaluations"] == 24 and r.alg.stats()["elites"] >= 2 and s["best_train"] == 1.0
