"""Analog tone task: sequences, fitness variants, the sim pipeline."""

import random

import pytest

from bgm.tasks import get_task
from bgm.tasks.tone_analog import noise_aware, thompson_fitness


def segs(levels_a, levels_b, dur=100.0):
    return [{"tone": "A", "dur_us": dur, "high_us": a * dur, "edges": 0} for a in levels_a] + [
        {"tone": "B", "dur_us": dur, "high_us": b * dur, "edges": 0} for b in levels_b
    ]


def test_sequences_valid_and_counterbalanced():
    t = get_task("tone-analog")
    s0, s1 = t.stimulus("train", 1, 0), t.stimulus("train", 1, 1)
    for s in (s0, s1, t.stimulus("heldout", 1)):
        tones = "".join(x for x, _ in s.seq)
        assert all(tones[i : i + 4] in ("ABBA", "BAAB") for i in range(0, len(tones), 4))
        assert tones.count("A") == tones.count("B")
    assert t.stimulus("heldout", 1).seq == t.stimulus("heldout", 99).seq
    h = s0.header(clocked=True)
    assert h.startswith("T clk=1 ") and "settle_us=50000" in h and h.endswith("\n")
    with pytest.raises(ValueError):
        get_task("tone-analog", settle_us=600_000)


def test_noise_aware_removes_abs_bias():
    rnd = random.Random(0)
    # no real separation, noisy readout: Thompson's |diff| is positive on average, noise-aware is not
    th, na = [], []
    for _ in range(200):
        s = segs([0.5 + rnd.gauss(0, 0.05) for _ in range(6)], [0.5 + rnd.gauss(0, 0.05) for _ in range(6)])
        th.append(thompson_fitness(s))
        na.append(noise_aware(s)[0])
    assert sum(th) / len(th) > 0.015 and sum(na) / len(na) < 0
    # a real discriminator scores high in both
    s = segs([0.95] * 6, [0.05] * 6)
    assert thompson_fitness(s) == pytest.approx(0.9) and noise_aware(s)[0] == pytest.approx(0.9)
    assert noise_aware(s, k1=0.5, k2=0.5)[1] == pytest.approx(0.45)


def test_score_metrics_and_solved():
    t = get_task("tone-analog", k1=1.0, k2=1.0)
    sc = t.score_segments(segs([0.95] * 6, [0.05] * 6))
    assert set(sc.metrics) >= {"thompson_raw", "thompson_calibrated", "noise_aware", "diff", "se"}
    assert t.solved(sc)
    assert not t.solved(t.score_segments(segs([0.6] * 6, [0.5] * 6)))


def test_sim_pipeline_wire_and_constant():
    from bgm.backends import get_backend
    from bgm.modes import get_mode

    m = get_mode("thompson")
    t = get_task("tone-analog", seg_us=20_000, settle_us=1_000, fa=1000, fb=10000)
    be = get_backend("sim", mode=m, tone_hz=100_000)
    stim = t.stimulus("train", 1, 0)
    wire, const = be.evaluate([m.wire_genome(), m.constant_genome(1)], stim)
    sw, sc = t.score_evaluation(stim, wire), t.score_evaluation(stim, const)
    # a wire copies both tones (duty 0.5 each) and a constant does not separate: neither discriminates
    assert abs(sw.metrics["diff"]) < 0.05 and sc.metrics["diff"] == 0


def test_varmax_task_and_config(tmp_path):
    import yaml

    from bgm.backends.base import Evaluation
    from bgm.config import load_config

    t = get_task("varmax")
    st = t.stimulus("train", 1, 0)
    sc = t.score_evaluation(st, Evaluation(None, None, True, {"variance": 409.5}))
    assert sc.fitness == pytest.approx(0.1) and sc.metrics["variance_counts"] == 409.5
    base = {
        "name": "v",
        "mode": {"name": "twoin", "params": {"preset": "fabric8"}},
        "task": {"name": "varmax"},
        "algorithm": {"name": "microbial"},
        "budget": {"generations": 1},
        "boards": {"serials": ["0000000000000000"]},
    }
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(dict(base, backend={"name": "varmax"})))
    assert load_config(str(p)).backend.name == "varmax"
    for bad in (
        dict(base, backend={"name": "sim"}),
        dict(base, backend={"name": "clocked-digital-stream"}),
        dict(base, task={"name": "delay-line"}, backend={"name": "varmax"}),
    ):
        p.write_text(yaml.safe_dump(bad))
        with pytest.raises(ValueError):
            load_config(str(p))


def test_varmax_stimulus_header():
    t = get_task("varmax", seg_us=150000, settle_us=50000, vdec=10)
    st = t.stimulus("train", 1, 0)
    assert st.kind == "varmax"
    h = st.header(clocked=False)
    assert h.startswith("T clk=0 ") and "tonesrc=none" in h and "vdec=10" in h and "settle_us=50000" in h
    assert h.endswith("seq=A150000\n")
