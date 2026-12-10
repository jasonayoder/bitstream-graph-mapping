"""Pulse-count (target frequency) task: stimulus header, window frequencies, fitness ordering, solved rule,
config validation and genome seeding. No hardware."""

import json
import math

import pytest
import yaml

from bgm.backends.base import Evaluation
from bgm.config import load_config
from bgm.recorder import genome_hex
from bgm.scheduler import Runner
from bgm.tasks import get_task
from bgm.tasks.pulsecount import window_freqs


def segs(freqs, win_us=200_000, lead_edges=5):
    out = [{"tone": "A", "dur_us": 100_000, "edges": lead_edges}]
    out += [{"tone": "A", "dur_us": win_us, "edges": round(f * win_us / 1e6)} for f in freqs]
    return out


def ev(freqs, **kw):
    return Evaluation(None, None, True, {"segments": segs(freqs, **kw)})


def test_header_and_windows():
    t = get_task("pulsecount", target_hz=1e6, windows=3, window_us=50_000, lead_us=20_000)
    h = t.stimulus("train", 1).header(False)
    assert h == "T clk=0 div=1 fa=1000 fb=1000 settle_us=0 report=edges tonesrc=none vdec=25 seq=A20000,A50000,A50000,A50000\n"
    ho = t.stimulus("heldout", 1)
    assert ho.windows == 10 and ho.window_us == 500_000
    # lead segment is skipped; edges per second
    assert window_freqs(segs([1e6, 2e6])) == [1e6, 2e6]


def test_fitness_ordering():
    t = get_task("pulsecount", target_hz=1e6)
    f = lambda fr: t.score_evaluation(None, ev(fr)).fitness
    exact, near, off20, far, dead = f([1e6] * 5), f([1.03e6] * 5), f([1.2e6] * 5), f([8e6] * 5), f([0] * 5)
    assert exact == pytest.approx(1.0, abs=1e-6)
    assert exact > near > off20 > far > dead >= 0
    # log symmetry: x2 and /2 score alike
    assert f([2e6] * 5) == pytest.approx(f([5e5] * 5), rel=1e-9)
    # the WORST window decides: one bad window costs, a stable wrong frequency can beat an unstable right one
    assert f([1e6, 1e6, 1e6, 1e6, 1.5e6]) < f([1.1e6] * 5)
    # a dead window counts as the worst case
    assert f([1e6, 1e6, 1e6, 1e6, 0]) < f([3e6] * 5)


def test_metrics_and_solved():
    t = get_task("pulsecount", target_hz=1e5, solved_tol=0.03)
    s = t.score_evaluation(None, ev([1.02e5, 0.99e5, 1.0e5, 1.01e5, 1.0e5]))
    assert s.metrics["rel_err_worst"] == pytest.approx(0.02, abs=2e-3) and s.metrics["n_dead"] == 0
    assert s.metrics["spread"] == pytest.approx(1.02 / 0.99 - 1, abs=3e-3)
    assert t.solved(t.heldout_evaluation(None, ev([1.02e5, 0.99e5, 1.0e5])))
    assert not t.solved(t.heldout_evaluation(None, ev([1.05e5, 1.0e5, 1.0e5])))
    assert not t.solved(t.heldout_evaluation(None, ev([1e5, 1e5, 0])))
    d = t.score_evaluation(None, ev([0, 0, 0, 0, 0])).metrics
    assert d["n_dead"] == 5 and d["e_worst"] == t.e_dead


@pytest.mark.parametrize(
    "kw",
    [{"target_hz": 0}, {"target_hz": 3e7}, {"windows": 0}, {"window_us": 10}, {"target_hz": 50, "window_us": 100_000}, {"tol": 0}],
)
def test_param_validation(kw):
    with pytest.raises(ValueError):
        get_task("pulsecount", **kw)


BASE = {
    "name": "pc",
    "seed": 5,
    "mode": {"name": "twoin", "params": {"preset": "fabric8", "inputs": "news_own_zero", "output": "pin_gene", "no_input": True}},
    "task": {"name": "pulsecount", "params": {"target_hz": 1e6}},
    "algorithm": {"name": "microbial", "params": {"pop": 8, "radius": 2, "infection": 0.5, "flips": 2.0}},
    "backend": {"name": "tone", "params": {}},
    "budget": {"generations": 2},
    "clocked": False,
    "boards": {"serials": ["X"]},
}


def write(tmp_path, cfg, name="c.yaml"):
    p = tmp_path / name
    p.write_text(yaml.safe_dump(cfg))
    return str(p)


def test_config_rules(tmp_path):
    load_config(write(tmp_path, BASE))
    bad = {**BASE, "backend": {"name": "stream", "params": {}}}
    with pytest.raises(Exception, match="tone backend"):
        load_config(write(tmp_path, bad, "b.yaml"))
    bad = {**BASE, "backend": {"name": "sim", "params": {}}}
    with pytest.raises(Exception, match="tone backend"):
        load_config(write(tmp_path, bad, "b2.yaml"))


def test_seed_genomes(tmp_path):
    cfg0 = load_config(write(tmp_path, BASE))
    from bgm.modes import get_mode

    m = get_mode(cfg0.mode.name, **cfg0.mode.params)
    g = [1, 0] * (m.genome_length // 2)
    run = tmp_path / "srcrun"
    run.mkdir()
    (run / "best.json").write_text(json.dumps({"genome": genome_hex(g)}))
    cfg = load_config(write(tmp_path, {**BASE, "seed_genomes": [str(run)], "seed_mutants": 5, "seed_flips": 4.0}, "s.yaml"))
    cfg.recorder.root = str(tmp_path / "runs")
    r = Runner.start(cfg, log=lambda *_: None)
    pop = r.alg.initial
    assert len(pop) == 6 and pop[0] == g
    assert all(len(x) == m.genome_length for x in pop)
    ham = [sum(a != b for a, b in zip(g, x)) for x in pop[1:]]
    assert any(h > 0 for h in ham) and max(ham) < 40 and sum(ham) / len(ham) < 12
    # reproducible
    r2 = Runner.start(cfg, log=lambda *_: None)
    assert r2.alg.initial == pop
    # wrong length refused
    (run / "best.json").write_text(json.dumps({"genome": genome_hex(g[:100])}))
    with pytest.raises(ValueError, match="bits"):
        Runner.start(cfg, log=lambda *_: None)
