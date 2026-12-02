"""Search-algorithm interface (ask/tell) and registry.

    alg = get_algorithm("thompson_ga", n_bits=576, seed=1, pop=50)
    while not done:
        genomes = alg.ask()                       # list of 0/1 lists
        alg.tell(genomes, fitnesses, measures)    # measures only used by QD algorithms
The scheduler owns evaluation, budgets, checkpoints (algorithms are pickled whole) and recording.
DEAP operators use Python's global ``random``; every algorithm keeps a private state (``PrivateRandom``) so runs
are reproducible and independent of other code using ``random``.
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod

ALGORITHMS: dict[str, type[Algorithm]] = {}


def register_algorithm(name):
    def deco(cls):
        cls.name = name
        ALGORITHMS[name] = cls
        return cls

    return deco


def get_algorithm(name, **kw) -> Algorithm:
    if name not in ALGORITHMS:
        raise KeyError(f"unknown algorithm {name!r}; known: {sorted(ALGORITHMS)}")
    return ALGORITHMS[name](**kw)


class PrivateRandom:
    """Context manager running code with the global ``random`` set to a private state."""

    def __init__(self, seed):
        self.state = random.Random(seed).getstate()

    def __enter__(self):
        self._outer = random.getstate()
        random.setstate(self.state)
        return random

    def __exit__(self, *exc):
        self.state = random.getstate()
        random.setstate(self._outer)
        return False


class Algorithm(ABC):
    name = "?"
    uses_measures = False

    def __init__(self, n_bits: int, seed: int = 0, initial=None):
        self.n_bits = n_bits
        self.rand = PrivateRandom(seed)
        self.initial = [list(map(int, g)) for g in (initial or [])]
        self.generation = 0
        self.evaluations = 0
        self.best_genome: list[int] | None = None
        self.best_fitness = float("-inf")

    def random_genome(self, R) -> list[int]:
        return [R.randint(0, 1) for _ in range(self.n_bits)]

    def initial_population(self, R, n) -> list[list[int]]:
        pop = [list(g) for g in self.initial[:n]]
        return pop + [self.random_genome(R) for _ in range(n - len(pop))]

    @abstractmethod
    def ask(self) -> list[list[int]]: ...

    @abstractmethod
    def _tell(self, genomes, fitnesses, measures) -> None: ...

    def tell(self, genomes, fitnesses, measures=None) -> None:
        self.evaluations += len(genomes)
        for g, f in zip(genomes, fitnesses):
            if f > self.best_fitness:
                self.best_fitness, self.best_genome = float(f), list(g)
        self._tell(genomes, list(map(float, fitnesses)), measures)
        self.generation += 1

    def stats(self) -> dict:
        return {"generation": self.generation, "evaluations": self.evaluations, "best": self.best_fitness}
