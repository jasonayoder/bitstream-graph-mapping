"""Pulse-count (target frequency) task: stimulus header, window frequencies, fitness ordering, solved rule,
config validation and genome seeding. No hardware."""

import json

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
    assert (
        h == "T clk=0 div=1 fa=1000 fb=1000 settle_us=0 report=edges tonesrc=none vdec=25 "
        "seq=A20000,A50000,A50000,A50000\n"
    )
    ho = t.stimulus("heldout", 1)
    assert ho.windows == 10 and ho.window_us == 500_000
    # lead segment is skipped; edges per second
    assert window_freqs(segs([1e6, 2e6])) == [1e6, 2e6]


def test_fitness_ordering():
    t = get_task("pulsecount", target_hz=1e6)

    def f(fr):
        return t.score_evaluation(None, ev(fr)).fitness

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
    [
        {"target_hz": 0},
        {"target_hz": 3e7},
        {"windows": 0},
        {"window_us": 10},
        {"target_hz": 50, "window_us": 100_000},
        {"tol": 0},
    ],
)
def test_param_validation(kw):
    with pytest.raises(ValueError):
        get_task("pulsecount", **kw)


BASE = {
    "name": "pc",
    "seed": 5,
    "mode": {
        "name": "twoin",
        "params": {"preset": "fabric8", "inputs": "news_own_zero", "output": "pin_gene", "no_input": True},
    },
    "task": {"name": "pulsecount", "params": {"target_hz": 1e6}},
    "algorithm": {"name": "microbial", "params": {"pop": 8, "radius": 2, "infection": 0.5, "flips": 2.0}},
    "backend": {"name": "timed-analog-measurement", "params": {}},
    "budget": {"generations": 2},
    "clocked": False,
    "boards": {"serials": ["0000000000000000"]},
}


def write(tmp_path, cfg, name="c.yaml"):
    p = tmp_path / name
    p.write_text(yaml.safe_dump(cfg))
    return str(p)


def test_config_rules(tmp_path):
    load_config(write(tmp_path, BASE))
    bad = {**BASE, "backend": {"name": "clocked-digital-stream", "params": {}}}
    with pytest.raises(Exception, match="timed-analog-measurement backend"):
        load_config(write(tmp_path, bad, "b.yaml"))
    bad = {**BASE, "backend": {"name": "sim", "params": {}}}
    with pytest.raises(Exception, match="timed-analog-measurement backend"):
        load_config(write(tmp_path, bad, "b2.yaml"))


# seeding is backend-independent: the sim backend keeps these tests free of IceStorm and of a template cache
SIM = {
    **BASE,
    "task": {"name": "delay-line", "params": {"d": 1}},
    "backend": {"name": "sim", "params": {}},
    "clocked": True,
}
SIM.pop("boards")


def test_seed_genomes(tmp_path):
    cfg0 = load_config(write(tmp_path, BASE))
    from bgm.modes import get_mode

    m = get_mode(cfg0.mode.name, **cfg0.mode.params)
    g = [1, 0] * (m.genome_length // 2)
    run = tmp_path / "srcrun"
    run.mkdir()
    (run / "best.json").write_text(json.dumps({"genome": genome_hex(g)}))
    cfg = load_config(
        write(tmp_path, {**SIM, "seed_genomes": [str(run)], "seed_mutants": 5, "seed_flips": 4.0}, "s.yaml")
    )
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


# ------------------------------------------------------------------------ oscillation task + QD pieces
def test_oscillation_task():
    t = get_task("oscillation")

    def f(fr):
        return t.score_evaluation(None, ev(fr))

    steady, wobbly, one_dead, slow = (
        f([1e6] * 5),
        f([1e6, 1.1e6, 1e6, 1e6, 1e6]),
        f([1e6, 1e6, 0, 1e6, 1e6]),
        f([300.0] * 5),
    )
    assert steady.fitness == pytest.approx(1.0) and steady.metrics["alive"]
    assert 0 < wobbly.fitness < steady.fitness and wobbly.metrics["spread"] == pytest.approx(0.1, abs=2e-3)
    assert one_dead.fitness == -1.0 and not one_dead.metrics["alive"] and one_dead.metrics["n_dead"] == 1
    assert slow.fitness == -1.0  # below min_hz
    assert not t.solved(steady)


def test_descriptors_log_freq_and_cone():
    from bgm.descriptors import Context, compute, get_descriptors
    from bgm.modes import get_mode

    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    g = m.constant_genome(0)
    ds = get_descriptors(["log_freq", "cone_size", "log_spread"])
    ctx = Context(m.decode(g, clocked=False), extra={"f_mean_hz": 1e6, "spread": 0.01})
    lf, cone, ls = compute(ds, ctx)
    assert lf == pytest.approx(6.0) and ls == pytest.approx(-2.0) and 0.5 <= cone <= 16.5
    dead = compute(ds, Context(m.decode(g, clocked=False), extra={"f_mean_hz": 0.0, "spread": float("inf")}))
    assert dead[0] == 3.0 and dead[2] == -4.0
    hi = compute(ds, Context(m.decode(g, clocked=False), extra={"f_mean_hz": 1e9, "spread": 1e5}))
    assert hi[0] == 7.6 and hi[2] == 2.0  # clamped


def test_map_elites_threshold_and_pool_order():
    import numpy as np

    from bgm.algorithms import get_algorithm

    n = 24
    pool = [[int(i == j) for j in range(n)] for i in range(10)]
    alg = get_algorithm(
        "map_elites",
        n_bits=n,
        seed=3,
        initial=pool,
        measure_ranges=[(0, 1), (0, 1)],
        dims=[4, 4],
        batch_size=4,
        threshold_min=0.0,
    )
    b1 = alg.ask()
    assert b1 == pool[:4]  # the warm-start pool is served first, in order, batch by batch
    alg.tell(b1, [0.5, -1.0, 0.7, 0.2], [[0.1, 0.1], [0.9, 0.9], [0.6, 0.2], [0.1, 0.1]])
    assert len(alg.archive) == 2  # the -1 objective is never archived; the weaker duplicate cell loses
    b2 = alg.ask()
    assert b2 == pool[4:8]
    alg.tell(b2, [0.3] * 4, [[0.3, 0.3], [0.4, 0.4], [0.5, 0.5], [0.6, 0.6]])
    b3 = alg.ask()
    assert b3[:2] == pool[8:10] and len(b3) == 4  # remainder of the pool, then mutants of archive elites
    assert np.asarray(b3).shape == (4, n)


def test_seed_pool_file(tmp_path):
    cfg0 = load_config(write(tmp_path, BASE))
    from bgm.modes import get_mode

    m = get_mode(cfg0.mode.name, **cfg0.mode.params)
    gs = [[1, 0] * (m.genome_length // 2), [0, 1] * (m.genome_length // 2)]
    pool = tmp_path / "pool.json"
    pool.write_text(json.dumps({"genomes": [genome_hex(g) for g in gs]}))
    cfg = load_config(write(tmp_path, {**SIM, "seed_genomes": [str(pool)]}, "p.yaml"))
    cfg.recorder.root = str(tmp_path / "runs")
    r = Runner.start(cfg, log=lambda *_: None)
    assert r.alg.initial == gs
