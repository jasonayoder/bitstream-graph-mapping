"""The pieces of the slow-oscillator MAP-Elites run (WORKLOG item 19), without hardware: the oscillation task's
steadiness × slowness objective, the uneven frequency bins (``freq_bin_slow``), the loop-tangle descriptor, and
MAP-Elites with elite re-measurement (a lucky measurement must not keep its cell)."""

from __future__ import annotations

import pytest

from bgm.algorithms import get_algorithm
from bgm.descriptors.registry import FREQ_BIN_EDGES, Context, _freq_bin_slow, _loop_tangle, largest_loop_tangle
from bgm.phenotype.model import Node, Phenotype
from bgm.tasks import get_task


class _Ev:
    """Just enough of an Evaluation: timed segments with edges (lead + 5 windows of 200 ms)."""

    def __init__(self, hz):
        self.info = {"segments": [{"dur_us": 100_000, "edges": 0}] + [{"dur_us": 200_000, "edges": int(h / 5)}
                                                                         for h in hz]}  # fmt: skip


def test_slowness_factor():
    """steadiness × (1 kHz / f)^0.1: equally steady, the slower circuit scores higher; off by default."""
    t = get_task("oscillation", spread_scale=0.03, slowness_exp=0.1)
    fast = t._score(_Ev([1e6] * 5)).fitness
    slow = t._score(_Ev([1e4] * 5)).fitness
    assert slow == pytest.approx(10**-0.1) and fast == pytest.approx(1e-3**0.1) and slow > fast
    assert get_task("oscillation")._score(_Ev([1e6] * 5)).fitness == pytest.approx(1.0)
    assert t._score(_Ev([500] * 5)).fitness == -1.0  # below min_hz: dead


def test_freq_bins_uneven():
    """34 bins: 0.05 decade at 1-10 kHz, 0.1 decade at 10-100 kHz, 0.5 decade to 3.16 MHz, one bin above."""
    assert len(FREQ_BIN_EDGES) == 34

    def b(f):
        return _freq_bin_slow(Context(None, extra={"f_mean_hz": f}))

    assert [b(f) for f in (1000, 1100, 9999, 10000, 99999, 100000, 1e6, 3.2e6, 4e7)] == [
        0.5, 0.5, 19.5, 20.5, 29.5, 30.5, 32.5, 33.5, 33.5]  # fmt: skip


def _ph(edges, out):
    """A phenotype from node -> list of source nodes (2-input nodes, function irrelevant here)."""
    nodes = {k: Node(inputs=tuple(("node", s) for s in v) or (("const", 0),), func=6) for k, v in edges.items()}
    return Phenotype(nodes=nodes, outputs={"out": ("node", out)})


def test_loop_tangle():
    """Largest strongly connected component of the output's cone, in doubling bins."""
    ring5 = _ph({i: [(i - 1) % 5] for i in range(5)}, 0)
    assert largest_loop_tangle(ring5) == 5 and _loop_tangle(Context(ring5)) == 4.5  # 5-8 nodes: bin 4
    selfloop = _ph({0: [0], 1: [0]}, 1)
    assert largest_loop_tangle(selfloop) == 1 and _loop_tangle(Context(selfloop)) == 1.5
    chain = _ph({0: [], 1: [0], 2: [1]}, 2)
    assert largest_loop_tangle(chain) == 0 and _loop_tangle(Context(chain)) == 0.5


def test_map_elites_remeasurement_catches_lucky_elite():
    """A genome that scored 1.0 once and 0.1 when re-measured ends with 0.1 (the worst); re-measured elites are
    appended to the batch; a re-measurement below threshold_min drops the elite."""
    alg = get_algorithm("map_elites", n_bits=8, seed=1, measure_ranges=[(0, 4)], dims=[4], threshold_min=0.0,
                        batch_size=4, reevaluate=0.5)  # fmt: skip
    g = alg.ask()
    assert len(g) == 4  # empty archive: nothing to re-measure yet
    alg.tell(g, [1.0, 0.2, 0.3, 0.4], [[0.5], [1.5], [2.5], [3.5]])
    g2 = alg.ask()
    assert len(g2) == 6  # 4 new + 2 re-measured elites
    re = g2[4:]
    fits = [-1.0] * 4 + [0.1, -1.0]  # new ones dead; first re-measured elite now poor, second dead
    meas = [[0.5]] * 4 + [None, None]
    d = {tuple(s): (o, m) for s, o, m in zip(*(alg.archive.data()[k] for k in ("solution", "objective", "measures")))}
    meas[4], meas[5] = list(d[tuple(re[0])][1]), list(d[tuple(re[1])][1])
    alg.tell(g2, fits, meas)
    after = {tuple(s): o for s, o in zip(alg.archive.data()["solution"], alg.archive.data()["objective"])}
    assert after[tuple(re[0])] == pytest.approx(min(d[tuple(re[0])][0], 0.1))
    assert tuple(re[1]) not in after
    assert alg.stats()["remeasured"] == 2 and alg.stats()["dropped"] == 1


def test_freq_bins_56():
    """56 bins: 0.05 decade at 1-10 kHz, 0.1 decade from 10 kHz to 40 MHz (stepping stones down from the fast end)."""
    from bgm.descriptors.registry import FREQ_BIN_EDGES_56, _freq_bin_slow56

    assert len(FREQ_BIN_EDGES_56) == 56

    def b(f):
        return _freq_bin_slow56(Context(None, extra={"f_mean_hz": f}))

    assert [b(f) for f in (1000, 9999, 10000, 1e5, 1e6, 1e7, 3.9e7, 1e8)] == [0.5, 19.5, 20.5, 30.5, 40.5, 50.5, 55.5,
                                                                              55.5]  # fmt: skip


def test_random_init_phase():
    """With ``random_init`` the emitter keeps emitting random genomes after the archive has members, then mutates."""
    alg = get_algorithm("map_elites", n_bits=64, seed=3, measure_ranges=[(0, 4)], dims=[4], threshold_min=0.0,
                        batch_size=4, random_init=8)  # fmt: skip
    g1 = alg.ask()
    alg.tell(g1, [0.5] * 4, [[0.5], [1.5], [2.5], [3.5]])
    g2 = alg.ask()  # still the random phase: not near any elite
    assert min(min(sum(x != y for x, y in zip(a, e)) for e in g1) for a in g2) > 10
    alg.tell(g2, [-1.0] * 4, [[0.5]] * 4)
    g3 = alg.ask()  # mutation phase: each child is a few flips from an elite
    assert max(min(sum(x != y for x, y in zip(a, e)) for e in g1) for a in g3) < 20


def _met(f, spread=0.001, alive=True):
    """Metrics of one oscillation measurement at frequency f with the given window-to-window spread."""
    return {"f_mean_hz": f, "f_min_hz": f / (1 + spread / 2), "f_max_hz": f * (1 + spread / 2), "alive": alive}


def _confirm_alg(**kw):
    """MAP-Elites with confirmation on a 4 × 4 grid; one genome per batch, no re-measurement unless asked."""
    return get_algorithm("map_elites", n_bits=16, seed=1, measure_ranges=[(0, 4), (0, 4)], dims=[4, 4],
                         threshold_min=0.0, batch_size=1, confirm=2, **kw)  # fmt: skip


def _round(alg, results):
    """One generation: ``results(i, genome)`` -> (objective, measures, metrics) for the i-th genome of the batch."""
    batch = alg.ask()
    out = [results(i, g) for i, g in enumerate(batch)]
    alg.batch_metrics = [o[2] for o in out]
    alg.tell(batch, [o[0] for o in out], [o[1] for o in out])
    return batch


def test_confirm_admits_only_circuits_that_repeat():
    """A steady circuit enters after 1 + 2 agreeing measurements; nothing enters on a single measurement."""
    alg = _confirm_alg()
    _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000)))
    assert alg.stats()["elites"] == 0 and alg.stats()["awaiting"] == 1  # one measurement: only a candidate
    batch = _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_300)))  # the newcomer + 2 confirmations
    assert len(batch) == 3
    s = alg.stats()
    assert s["confirmed"] == 1 and s["elites"] >= 1


def test_confirm_rejects_wandering_and_dead_circuits():
    """A circuit whose repeats differ by more than 3 %, or that is dead in a repeat, never enters — even though
    every single measurement looked steady."""
    for second in (_met(80_000), _met(0, alive=False)):
        alg = _confirm_alg()
        _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000)))
        _round(alg, lambda i, g, second=second: (0.5 if second["alive"] else -1.0, [1.5, 1.5], second) if i else
               (-1.0, [0.5, 0.5], _met(0, alive=False)))  # fmt: skip
        s = alg.stats()
        assert s["elites"] == 0 and s["confirmed"] == 0 and s["rejected"] == 1 and s["awaiting"] == 0


def test_confirm_ignores_unsteady_newcomers_and_evicts_drifted_elites():
    """A newcomer whose own windows disagree is not even a candidate; a confirmed elite that later measures 10 %
    away is removed, one that measures 1 % away stays."""
    alg = _confirm_alg()
    _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000, spread=0.2)))
    assert alg.stats()["candidates"] == 0
    for drift, kept in ((1.01, 1), (1.10, 0)):
        alg = _confirm_alg(reevaluate=1.0)
        _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000)))
        _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000)) if i else (-1.0, [0.5, 0.5], _met(0, alive=False)))
        assert alg.stats()["elites"] == 1
        _round(alg, lambda i, g, drift=drift: (0.5, [1.5, 1.5], _met(50_000 * drift)) if i else
               (-1.0, [0.5, 0.5], _met(0, alive=False)))  # fmt: skip
        assert alg.stats()["elites"] == kept and alg.stats()["evicted"] == 1 - kept


def test_block_copy_duplicates_a_patch_and_moves_the_output():
    """The duplication mutation copies a rectangle of nodes unchanged to another place, leaves the rest alone, and
    can move the output pin gene along with the copy."""
    import random

    from bgm.algorithms.qd import block_copy, gray4, ungray4

    assert [ungray4(gray4(v)) for v in range(16)] == list(range(16))
    W, H, nb = 16, 16, 3
    rnd = random.Random(3)
    base = [rnd.randint(0, 1) for _ in range(W * H * nb)] + gray4(5) + gray4(7)  # output at row 5, column 7
    moved = changed = 0
    for seed in range(300):
        out = block_copy(base, random.Random(seed), (W, H, nb), (6, 6))
        assert len(out) == len(base)
        diff = {i // nb for i in range(W * H * nb) if out[i] != base[i]}
        if not diff:
            continue
        changed += 1
        us, vs = [i % W for i in diff], [i // W for i in diff]
        assert max(us) - min(us) < 6 and max(vs) - min(vs) < 6  # all changes inside one block
        moved += out[-8:] != base[-8:]
    assert changed > 250 and moved > 0
    assert block_copy(base, random.Random(1), (W, H, nb)) != base


def test_consistency_score_lets_a_steadier_circuit_take_the_cell():
    """With a wide gate (20 %) and ``confirm_scale`` a circuit whose three measurements differ by 10 % may enter,
    and a circuit that repeats within 0.1 % then replaces it in the same cell — at equal raw objective."""
    alg = _confirm_alg(confirm_spread=0.2, confirm_scale=0.03)
    freqs = iter([50_000, 52_000, 55_000])  # the first circuit: three measurements 10 % apart
    _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(next(freqs))))
    _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(next(freqs))) if i else (-1.0, [0.5, 0.5], _met(0, alive=False)))
    assert alg.stats()["elites"] == 1
    loose = float(alg.archive.data()["objective"][0])
    assert loose < 0.5 / (1 + 0.09 / 0.03)  # scored down for its 10 % range
    _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000)))  # a newcomer in the same cell ...
    _round(alg, lambda i, g: (0.5, [1.5, 1.5], _met(50_000)) if i else (-1.0, [0.5, 0.5], _met(0, alive=False)))
    assert alg.stats()["elites"] == 1 and alg.stats()["confirmed"] == 2
    assert float(alg.archive.data()["objective"][0]) > 0.45 > loose  # ... that repeats exactly takes the cell


def test_stage_copy_repeats_the_block_at_the_output_and_moves_the_output():
    """The stage duplication copies the block that ends at the output node one block width to the right and puts
    the output on the copy; it declines when the copy would not fit."""
    import random

    from bgm.algorithms.qd import gray4, stage_copy, ungray4

    W, H, nb = 16, 16, 3
    rnd = random.Random(5)
    base = [rnd.randint(0, 1) for _ in range(W * H * nb)] + gray4(8) + gray4(5)  # output at row 8, column 5
    out = stage_copy(base, rnd, (W, H, nb), (4, 6, 3, 3))  # block columns 2..5, rows 5..10 -> columns 6..9
    assert out is not None and ungray4(out[-4:]) == 9 and out[-8:-4] == base[-8:-4]
    for v in range(H):
        for u in range(W):
            src = (u - 4, v) if 6 <= u <= 9 and 5 <= v <= 10 else (u, v)
            s, d = (src[1] * W + src[0]) * nb, (v * W + u) * nb
            assert out[d : d + nb] == base[s : s + nb]
    edge = base[: W * H * nb] + gray4(8) + gray4(14)  # output at column 14: the copy would leave the grid
    assert stage_copy(edge, rnd, (W, H, nb), (4, 6, 3, 3)) is None
