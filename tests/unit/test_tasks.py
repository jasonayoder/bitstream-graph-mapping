"""Digital task suite: targets, masks, seeds, scoring."""

import random

import pytest

from bgm.tasks import balanced_accuracy, get_task
from bgm.tasks.base import concat_inputs


def test_balanced_accuracy():
    assert balanced_accuracy([(1, 1), (0, 0)]) == 1.0
    assert balanced_accuracy([(1, 0), (0, 0), (0, 0)]) == 0.5
    assert balanced_accuracy([(0, 0)]) == 0.75  # a class without samples counts 0.5


def test_seeds_and_counts():
    t = get_task("delay-line", d=8)
    a, b = t.episodes("train", 1), t.episodes("train", 2)
    assert len(a) == 16 and len(t.episodes("heldout", 1)) == 64 and a[0].inputs != b[0].inputs
    assert t.episodes("heldout", 1)[0].inputs == t.episodes("heldout", 99)[0].inputs


def test_delay_and_constant_scores():
    t = get_task("delay-line", d=3)
    eps = t.episodes("train", 5)
    x = concat_inputs(eps)
    perfect = []
    for ep in eps:
        perfect += [ep.inputs[i - 3] if i >= 3 else 0 for i in range(len(ep.inputs))]
    assert t.score(eps, perfect).fitness == 1.0
    assert t.score(eps, [1] * len(x)).fitness == 0.5


def test_seq_detect_targets():
    t = get_task("seq-detect", pattern="101")
    for ep in t.episodes("train", 3)[:4]:
        x = ep.inputs
        for i in range(2, len(x)):
            assert ep.targets[i] == int(x[i - 2 : i + 1] == [1, 0, 1]) and ep.mask[i]
        assert not ep.mask[0] and not ep.mask[1]
    with pytest.raises(ValueError):
        get_task("seq-detect", pattern="011")


def test_pulse_counter_targets_and_joint_score():
    t = get_task("pulse-counter", k=1)
    eps = t.episodes("train", 1)
    ep = eps[0]
    c = 0
    for x, y in zip(ep.inputs, ep.targets):
        c += x
        assert y == (c >> 1) & 1
    # joint score with a trace in which node 0 = bit 0 and node 1 = bit 1 of the count: perfect
    trace = [[(cc >> 0) & 1, (cc >> 1) & 1] for e in eps for cc in e.meta["count"]]
    outs = [row[1] for row in trace]
    s = t.score(eps, outs, trace)
    assert s.fitness == 1.0 and s.metrics["scoring"] == "joint"
    assert t.score(eps, outs).metrics["scoring"] == "pin"


def test_debounce_filters_short_glitches():
    t = get_task("debounce", m=3)
    for ep in t.episodes("train", 2):
        x, y = ep.inputs, ep.targets
        for i in range(2, len(x)):
            if x[i] == x[i - 1] == x[i - 2]:
                assert y[i] == x[i]
            elif ep.mask[i]:
                assert y[i] == y[i - 1]


def test_tone_discrim_fitness():
    t = get_task("tone-discrim", target=8)
    eps = t.episodes("train", 0)
    assert len(eps) == 30
    ideal = [b for ep in eps for b in ep.targets]
    assert t.score(eps, ideal).fitness == 1.0
    assert t.score(eps, [1] * len(ideal)).fitness == 0.5
    rnd = random.Random(0)
    assert 0 <= t.score(eps, [rnd.randint(0, 1) for _ in ideal]).fitness <= 1
