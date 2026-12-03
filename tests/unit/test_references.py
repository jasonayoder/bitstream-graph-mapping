"""Reference circuits (controls) solve their tasks in the model, on both twoin input sets where applicable."""

import pytest

from bgm.backends import get_backend
from bgm.modes import get_mode
from bgm.tasks import get_task
from bgm.tasks.references import reference

NEWS = dict(preset="fabric8")
OWN0 = dict(preset="fabric8", inputs="news_own_zero", output="pin_gene")
CASES = [
    ("delay-line", {"d": 8}, NEWS),
    ("delay-line", {"d": 8}, OWN0),
    *[("seq-detect", {"pattern": p}, m) for p in ("10", "101", "1101", "11010") for m in (NEWS, OWN0)],
    *[("pulse-counter", {"k": k, "reset": r}, OWN0) for k in (1, 2, 3) for r in ("stream", "episode")],
    ("debounce", {"m": 2}, OWN0),
    ("debounce", {"m": 3}, NEWS),
    ("debounce", {"m": 3}, OWN0),
    *[("tone-discrim", {"target": T}, m) for T in (2, 4, 8) for m in (NEWS, OWN0)],
]


@pytest.mark.parametrize("task,params,mopts", CASES)
def test_reference_solves(task, params, mopts):
    m = get_mode("twoin", **mopts)
    t = get_task(task, **params)
    ref = reference(t, m)
    assert ref is not None
    be = get_backend("sim", mode=m)
    for split in ("train", "heldout"):
        stim = t.stimulus(split, 3)
        e = be.evaluate([ref], stim)[0]
        assert t.heldout_evaluation(stim, e).fitness == 1.0


def test_pulse_counter_reference_needs_own_input():
    assert reference(get_task("pulse-counter", k=1), get_mode("twoin", **NEWS)) is None


def test_pulse_counter_reset_semantics():
    t_stream, t_ep = get_task("pulse-counter", k=0, reset="stream"), get_task("pulse-counter", k=0, reset="episode")
    a, b = t_stream.episodes("train", 1), t_ep.episodes("train", 1)
    assert a[0].targets == b[0].targets  # identical first episode
    assert a[1].meta["count"][0] == a[0].meta["count"][-1] + a[1].inputs[0]  # stream: count carries over
    assert b[1].meta["count"][0] == b[1].inputs[0]  # episode: restarts
