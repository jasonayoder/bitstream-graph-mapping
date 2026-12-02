"""Algorithms: ask/tell contract, determinism, progress on OneMax, QD archives."""

import random

import numpy as np
import pytest

from bgm.algorithms import ALGORITHMS, get_algorithm

GA = ["thompson_ga", "mu_plus_lambda", "one_plus_lambda", "tournament_ga", "microbial"]
QD = ["map_elites", "cma_mae", "novelty", "dns"]


def onemax(gs):
    return [sum(g) / len(g) for g in gs]


def measures(gs):
    return [[sum(g[: len(g) // 2]) / (len(g) // 2), sum(g[len(g) // 2 :]) / (len(g) - len(g) // 2)] for g in gs]


def run(name, gens, seed=1, n=64):
    kw = {"measure_ranges": [(0, 1), (0, 1)]} if name in QD else {}
    if name in ("map_elites", "cma_mae"):
        kw["dims"] = [8, 8]
    a = get_algorithm(name, n_bits=n, seed=seed, **kw)
    for _ in range(gens):
        g = a.ask()
        assert all(len(x) == n and set(x) <= {0, 1} for x in g)
        a.tell(g, onemax(g), measures(g) if a.uses_measures else None)
    return a


@pytest.mark.parametrize("name", GA + QD)
def test_registered_deterministic_and_improves(name):
    assert name in ALGORITHMS
    a, b = run(name, 30), run(name, 30)
    assert a.best_genome == b.best_genome and a.evaluations == b.evaluations
    assert a.best_fitness > 0.62  # random genomes of 64 bits: ~0.5 +- 0.06


def test_global_random_untouched():
    random.seed(123)
    before = random.random()
    random.seed(123)
    run("thompson_ga", 3)
    assert random.random() == before


@pytest.mark.parametrize("name", QD)
def test_qd_elites_and_stats(name):
    a = run(name, 20)
    el = a.elites()
    assert el and all(0 <= e["objective"] <= 1 for e in el)
    s = a.stats()
    assert s["elites"] == len(el) and s["obj_max"] == pytest.approx(max(e["objective"] for e in el))


def test_initial_genomes_are_used():
    ref = [1] * 32
    for name in GA:
        a = get_algorithm(name, n_bits=32, seed=3, initial=[ref])
        assert ref in a.ask()
    a = get_algorithm("map_elites", n_bits=32, seed=3, initial=[ref], measure_ranges=[(0, 1)], dims=[4])
    assert ref in a.ask()


def test_thompson_elite_is_kept():
    a = get_algorithm("thompson_ga", n_bits=40, seed=2, pop=10)
    g = a.ask()
    f = onemax(g)
    a.tell(g, f)
    nxt = a.ask()
    assert nxt[0] == g[int(np.argmax(f))]
