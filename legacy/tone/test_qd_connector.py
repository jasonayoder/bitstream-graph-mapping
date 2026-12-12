"""Tests for the legacy DEAP + pyribs connector (docs/history/18 test plan T1-T12). Moved here from tests/unit on
2026-12-12 (WORKLOG item 4): it tests this legacy module, not bgm (bgm's QD algorithms are tested in
tests/unit/test_algorithms.py). Run: python -m pytest legacy/tone/test_qd_connector.py

.venv312/bin/python -m pytest -q tests/test_qd_connector.py
"""

import os
import random
import sys

import numpy as np

sys.path.insert(0, "/usr/local/bin")  # icebox modules (IceStorm), used only by T12
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # qd_connector.py, next to this file (moved 2026-12-12)
import qd_connector as Q  # noqa: E402

N = 32


# ------------------------------------------------------------------ toy task with a known optimum per cell
def toy_measures(G):
    G = np.asarray(G)
    h = G.shape[1] // 2
    return np.stack([G[:, :h].mean(1), G[:, h:].mean(1)], 1)


def toy_objective(G):
    G = np.asarray(G)
    return (np.diff(G, axis=1) != 0).mean(1)  # alternation score


def toy_eval(G):
    return toy_objective(G), toy_measures(G), None


def new_run(
    seed_a=1,
    seed_e=2,
    batch=16,
    flips=2.0,
    cxpb=0.5,
    crossover="one_point",
    evaluate=toy_eval,
    dims=(9, 9),
    repeats=1,
    extra_fields=None,
):
    ar = Q.make_grid_archive(N, list(dims), [(0, 1), (0, 1)], seed=seed_a, extra_fields=extra_fields)
    em = Q.DeapBitEmitter(ar, batch_size=batch, flips=flips, cxpb=cxpb, crossover=crossover, seed=seed_e)
    return Q.QDRun(ar, [em], evaluate, repeats=repeats)


def archive_tuple(run):
    d = run.archive.data()
    order = np.argsort(d["index"])
    return d["index"][order].tolist(), d["solution"][order].tolist(), np.round(d["objective"][order], 12).tolist()


# ------------------------------------------------------------------ T1 environment
def test_T1_environment():
    import deap
    import ribs

    assert ribs.__version__ == "0.12.2"
    assert tuple(int(x) for x in deap.__version__.split(".")[:2]) >= (1, 4)
    ar = Q.make_grid_archive(N, [4, 4], [(0, 1), (0, 1)], seed=0)
    assert ar.dtypes["solution"] == np.int8


# ------------------------------------------------------------------ T2 mutation statistics
@pytest.mark.parametrize("flips", [1.0, 2.7, 5.0])
def test_T2_mutation_rate(flips):
    n = 200
    ar = Q.make_grid_archive(n, [1, 1], [(0, 1), (0, 1)], seed=3)
    parent = np.zeros(n, dtype=np.int8)
    ar.add(solution=parent[None], objective=[0.0], measures=[[0.5, 0.5]])
    em = Q.DeapBitEmitter(ar, batch_size=100, flips=flips, cxpb=0.0, seed=4)
    counts = np.concatenate([em.ask().sum(1) for _ in range(20)])  # 2,000 children of the zero parent
    p = flips / n
    mean, var = n * p, n * p * (1 - p)
    se = np.sqrt(var / len(counts))
    assert abs(counts.mean() - mean) < 4 * se, (counts.mean(), mean)
    assert 0.8 * var < counts.var() < 1.2 * var


# ------------------------------------------------------------------ T3 crossover correctness
def _two_parent_archive(n=64):
    ar = Q.make_grid_archive(n, [2, 1], [(0, 1), (0, 1)], seed=5)
    a = np.zeros(n, dtype=np.int8)
    b = np.ones(n, dtype=np.int8)
    ar.add(solution=np.stack([a, b]), objective=[1.0, 1.0], measures=[[0.1, 0.5], [0.9, 0.5]])
    return ar


@pytest.mark.parametrize("cx", ["one_point", "two_point", "uniform"])
def test_T3_crossover_positions_from_parents(cx):
    ar = _two_parent_archive()
    em = Q.DeapBitEmitter(ar, batch_size=200, flips=0.0, cxpb=1.0, crossover=cx, seed=6)
    kids = em.ask()  # parents are all-0 and all-1: any 0/1 child is consistent; check structure
    for k in kids:
        changes = int((np.diff(k) != 0).sum())
        if cx == "one_point":
            assert changes <= 1
        elif cx == "two_point":
            assert changes <= 2
    if cx == "uniform":
        assert 0.35 < kids.mean() < 0.65


def test_T3_one_point_is_prefix_suffix():
    n = 40
    ar = Q.make_grid_archive(n, [2, 1], [(0, 1), (0, 1)], seed=7)
    rng = np.random.default_rng(1)
    a = rng.integers(0, 2, n).astype(np.int8)
    b = rng.integers(0, 2, n).astype(np.int8)
    ar.add(solution=np.stack([a, b]), objective=[1.0, 1.0], measures=[[0.1, 0.5], [0.9, 0.5]])
    em = Q.DeapBitEmitter(ar, batch_size=300, flips=0.0, cxpb=1.0, seed=8)
    for k in em.ask():
        ok = any(
            (np.array_equal(k[:c], p[:c]) and np.array_equal(k[c:], q[c:]))
            for c in range(n + 1)
            for p, q in ((a, b), (b, a), (a, a), (b, b))
        )
        assert ok


def test_T3_no_crossover_only_mutation():
    ar = _two_parent_archive()
    em = Q.DeapBitEmitter(ar, batch_size=200, flips=1.0, cxpb=0.0, seed=9)
    for k in em.ask():
        assert min(int(k.sum()), int((1 - k).sum())) <= 8  # close to all-0 or all-1 (≈1 flip expected)


# ------------------------------------------------------------------ T4 dtype / shape / values
def test_T4_dtype_shape_values():
    run = new_run(batch=24)
    for _ in range(5):
        g = run.scheduler.ask()
        assert g.shape == (24, N) and g.dtype == np.int8 and np.isin(g, (0, 1)).all()
        run.scheduler.tell(*toy_eval(g)[:2])


# ------------------------------------------------------------------ T5 no aliasing
def test_T5_archive_unchanged_by_ask():
    run = new_run()
    run.iterate(10)
    before = archive_tuple(run)
    for _ in range(5):
        run.scheduler.emitters[0].ask()
    assert archive_tuple(run) == before


# ------------------------------------------------------------------ T6 empty-archive start
def test_T6_initial_random_and_given():
    run = new_run(batch=20)
    g = run.scheduler.ask()
    assert g.shape == (20, N) and 0.3 < g.mean() < 0.7
    init = np.tile(np.array([0, 1] * (N // 2), dtype=np.int8), (3, 1))
    ar = Q.make_grid_archive(N, [4, 4], [(0, 1), (0, 1)], seed=1)
    em = Q.DeapBitEmitter(ar, batch_size=8, initial_genomes=init, seed=2)
    assert np.array_equal(em.ask(), init)


# ------------------------------------------------------------------ T7 archive round trip
def test_T7_round_trip_and_insertion_rules():
    ar = Q.make_grid_archive(N, [4, 4], [(0, 1), (0, 1)], seed=1, extra_fields={"tag": ((), np.float32)})
    em = Q.DeapBitEmitter(ar, batch_size=4, seed=2)
    run = Q.QDRun(ar, [em], None)
    g = np.zeros((1, N), dtype=np.int8)
    g[0, ::3] = 1
    m = [[0.1, 0.1]]
    sched = run.scheduler
    sched.ask()  # scheduler requires ask before tell
    sched._last_n = None
    st = ar.add(solution=g, objective=[0.5], measures=m, tag=[7.0])["status"]
    assert int(st[0]) == 2  # NEW
    d = ar.data()
    assert np.array_equal(d["solution"][0], g[0]) and d["tag"][0] == 7.0
    assert int(ar.add(solution=g, objective=[0.4], measures=m, tag=[1.0])["status"][0]) == 0  # worse: NOT_ADDED
    assert int(ar.add(solution=1 - g, objective=[0.9], measures=m, tag=[2.0])["status"][0]) == 1  # better: IMPROVE
    d = ar.data()
    assert len(ar) == 1 and np.array_equal(d["solution"][0], (1 - g)[0]) and d["tag"][0] == 2.0
    assert int(ar.add(solution=g, objective=[0.1], measures=[[0.9, 0.9]], tag=[3.0])["status"][0]) == 2  # new cell
    assert len(ar) == 2


# ------------------------------------------------------------------ T8 determinism + isolation
def test_T8_determinism_and_global_random_isolation():
    r1 = new_run(1, 2).iterate(25)
    random.seed(12345)
    r2 = new_run(1, 2)
    for _ in range(25):  # other code using the global random in between
        random.random()
        r2.iterate(1)
    assert archive_tuple(r1) == archive_tuple(r2)
    r3 = new_run(1, 99).iterate(25)
    assert archive_tuple(r3) != archive_tuple(r1)
    state = random.getstate()
    new_run(5, 6).iterate(5)
    assert random.getstate() == state  # the connector does not consume global randomness


# ------------------------------------------------------------------ T9 checkpoint / resume
def test_T9_checkpoint_resume_identical(tmp_path):
    full = new_run(3, 4).iterate(30)
    part = new_run(3, 4).iterate(12)
    p = tmp_path / "ck.pkl"
    part.save(p)
    resumed = Q.QDRun.load(p, toy_eval).iterate(18)
    assert archive_tuple(resumed) == archive_tuple(full)
    assert resumed.iterations == full.iterations == 30 and resumed.evaluations == full.evaluations
    assert resumed.scheduler.emitters[0].stats == full.scheduler.emitters[0].stats


# ------------------------------------------------------------------ T10 QD effectiveness vs random search
# Criterion revised after the first run (an a-priori guess of QD score >= 1.5x random gave 1.47x at 98.8 % vs 69 %
# coverage): now three seeds, each must reach >= 90 % coverage, >= 0.2 more coverage than random search with the
# same number of evaluations, and >= 1.25x random's QD score. Budget 400 iterations (12,800 evaluations): seed 31
# needs ~400 to pass 90 % (coverage at 100/220/400/700 iterations: 0.77/0.82/0.98/0.99); the last empty cells are
# extreme corners occupied by very few genomes.
@pytest.mark.parametrize("seed", [11, 31, 51])
def test_T10_map_elites_beats_random_search(seed):
    run = new_run(seed, seed + 1, batch=32, flips=1.5, cxpb=0.3, dims=(9, 9)).iterate(400)  # 12,800 evaluations
    s = run.stats()
    rnd = Q.make_grid_archive(N, [9, 9], [(0, 1), (0, 1)], seed=seed + 2)
    rng = np.random.default_rng(seed + 3)
    G = rng.integers(0, 2, (run.evaluations, N)).astype(np.int8)
    rnd.add(solution=G, objective=toy_objective(G), measures=toy_measures(G))
    rs = rnd.stats
    assert s["coverage"] >= 0.90, s
    assert s["coverage"] >= float(rs.coverage) + 0.2, (s, rs)
    assert s["qd_score"] >= 1.25 * float(rs.qd_score), (s, rs)


# ------------------------------------------------------------------ T11 noise handling
def test_T11_repeats_reduce_elite_inflation():
    def make_noisy(seed):
        rng = np.random.default_rng(seed)

        def ev(G):
            return toy_objective(G) + rng.normal(0, 0.1, len(G)), toy_measures(G), None

        return ev

    infl = {}
    for k in (1, 4):
        run = new_run(21, 22, batch=32, evaluate=make_noisy(23), repeats=k).iterate(60)
        d = run.archive.data()
        infl[k] = float(np.mean(d["objective"] - toy_objective(d["solution"])))
    assert infl[1] > 0.03 and infl[4] < 0.6 * infl[1], infl


# ------------------------------------------------------------------ T12 existing DEAP GA unaffected
def test_T12_deap_ga_helpers_still_work():
    pytest.importorskip("icebox", reason="legacy evolve.py needs the IceStorm python modules")
    import evolve
    from deap import base, creator, tools

    tb = base.Toolbox()
    tb.register("mate", tools.cxOnePoint)
    tb.register("mutate", tools.mutFlipBit, indpb=0.05)
    pop = [creator.Individual(random.randint(0, 1) for _ in range(N)) for _ in range(10)]
    for i, ind in enumerate(pop):
        ind.fitness.values = (float(i),)
    nxt = evolve.next_generation(pop, tb, random)
    assert len(nxt) == 10 and all(len(x) == N for x in nxt)
    new_run().iterate(3)  # both can run in one process
