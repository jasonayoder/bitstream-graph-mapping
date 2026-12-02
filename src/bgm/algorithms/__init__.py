"""Search algorithms (``get_algorithm(name, n_bits=..., seed=..., **params)``): DEAP GA family + pyribs QD."""

from bgm.algorithms import ga, qd  # noqa: F401  (register)
from bgm.algorithms.base import ALGORITHMS, Algorithm, get_algorithm, register_algorithm

__all__ = ["ALGORITHMS", "Algorithm", "get_algorithm", "register_algorithm"]
