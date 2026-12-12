"""The search-algorithm interface (ask/tell) and the registry of algorithms.

Every algorithm is used the same way by the runner::

    alg = get_algorithm("thompson_ga", n_bits=576, seed=1, pop=50)
    while not done:
        genomes = alg.ask()                       # a batch of genomes (lists of 0/1) to evaluate
        alg.tell(genomes, fitnesses, measures)    # their scores; measures only used by QD algorithms

Algorithms never evaluate anything themselves, so the same algorithm runs with the simulator or with boards. The
runner owns evaluation, budgets, checkpoints (an algorithm is pickled whole, including its random state) and
recording. DEAP's operators use Python's global ``random``; every algorithm therefore keeps a private random state
(``PrivateRandom``), so a run is reproducible from its seed and unaffected by other code that uses ``random``."""

from __future__ import annotations

import random
from abc import ABC, abstractmethod

ALGORITHMS: dict[str, type[Algorithm]] = {}


def register_algorithm(name):
    """Class decorator: register an algorithm under ``name`` so a config can select it."""

    def deco(cls):
        """Store the class in the registry and give it its name."""
        cls.name = name
        ALGORITHMS[name] = cls
        return cls

    return deco


def get_algorithm(name, **kw) -> Algorithm:
    """Create the algorithm registered under ``name`` with the given parameters (``n_bits``, ``seed``, ``initial``
    and the config's ``params``)."""
    if name not in ALGORITHMS:
        raise KeyError(f"unknown algorithm {name!r}; known: {sorted(ALGORITHMS)}")
    return ALGORITHMS[name](**kw)


class PrivateRandom:
    """Context manager running code with the global ``random`` set to a private state."""

    def __init__(self, seed):
        """Start a private random state from ``seed``."""
        self.state = random.Random(seed).getstate()

    def __enter__(self):
        """Swap the private state into the global ``random`` (remembering the outside state) and return the module."""
        self._outer = random.getstate()
        random.setstate(self.state)
        return random

    def __exit__(self, *exc):
        """Save the advanced private state and restore the outside state."""
        self.state = random.getstate()
        random.setstate(self._outer)
        return False


class Algorithm(ABC):
    """Base class of all search algorithms: genome length, private random state, initial genomes, counters
    (generations, evaluations) and the best genome seen so far. Subclasses implement ``ask`` and ``_tell``."""

    name = "?"
    uses_measures = False

    def __init__(self, n_bits: int, seed: int = 0, initial=None):
        """Common setup: ``n_bits`` (genome length, from the mode), ``seed`` (from the config) and ``initial``
        (genomes the first population starts from: references and warm-start genomes)."""
        self.n_bits = n_bits
        self.rand = PrivateRandom(seed)
        self.initial = [list(map(int, g)) for g in (initial or [])]
        self.generation = 0
        self.evaluations = 0
        self.best_genome: list[int] | None = None
        self.best_fitness = float("-inf")

    def random_genome(self, R) -> list[int]:
        """A uniformly random genome, drawn from the random state ``R``."""
        return [R.randint(0, 1) for _ in range(self.n_bits)]

    def initial_population(self, R, n) -> list[list[int]]:
        """The first population of size ``n``: the initial genomes first (at most ``n``), the rest random."""
        pop = [list(g) for g in self.initial[:n]]
        return pop + [self.random_genome(R) for _ in range(n - len(pop))]

    @abstractmethod
    def ask(self) -> list[list[int]]:
        """The next batch of genomes to evaluate."""
        ...

    @abstractmethod
    def _tell(self, genomes, fitnesses, measures) -> None:
        """Algorithm-specific part of ``tell``: update the population or archive with the batch's results."""
        ...

    def tell(self, genomes, fitnesses, measures=None) -> None:
        """Receive the results of the batch from ``ask``: update the counters and the best genome, then the
        algorithm's own state (``_tell``); one call = one generation."""
        self.evaluations += len(genomes)
        for g, f in zip(genomes, fitnesses):
            if f > self.best_fitness:
                self.best_fitness, self.best_genome = float(f), list(g)
        self._tell(genomes, list(map(float, fitnesses)), measures)
        self.generation += 1

    def stats(self) -> dict:
        """Statistics for ``generations.jsonl`` and the progress line (subclasses add population or archive figures)."""
        return {"generation": self.generation, "evaluations": self.evaluations, "best": self.best_fitness}
