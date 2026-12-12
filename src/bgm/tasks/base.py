"""Task plugin API.

A task supplies episodes (input stream, target per cycle, scored-cycle mask) for a split (``train`` for selection,
``heldout`` for validation) and scores the sampled outputs. Episodes are played back to back in one stream (zero
start at configuration; the register state carries over between episodes - decision 9: start-state panel later).

Register a task with ``@register_task("name")``; ``get_task(name, **params)`` builds it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

TASKS: dict[str, type[Task]] = {}


def register_task(name: str):
    def deco(cls):
        cls.name = name
        TASKS[name] = cls
        return cls

    return deco


def get_task(name: str, **params) -> Task:
    if name not in TASKS:
        raise KeyError(f"unknown task {name!r}; known: {sorted(TASKS)}")
    return TASKS[name](**params)


@dataclass
class Episode:
    inputs: list[int]
    targets: list[int]
    mask: list[bool]
    meta: dict = field(default_factory=dict)


@dataclass
class Score:
    fitness: float  # selection objective (higher is better)
    metrics: dict = field(default_factory=dict)  # balanced accuracy, rates, ...


def balanced_accuracy(pairs) -> float:
    """pairs: iterable of (target, output) -> 0.5 * (TPR + TNR); a class with no samples counts 0.5."""
    tp = p = tn = n = 0
    for t, o in pairs:
        if t:
            p += 1
            tp += o == 1
        else:
            n += 1
            tn += o == 0
    return 0.5 * ((tp / p if p else 0.5) + (tn / n if n else 0.5))


def scored_pairs(episodes, outs):
    k = 0
    for ep in episodes:
        o = outs[k : k + len(ep.inputs)]
        k += len(ep.inputs)
        for t, m in enumerate(ep.mask):
            if m:
                yield ep.targets[t], o[t]


def concat_inputs(episodes) -> list[int]:
    return [b for ep in episodes for b in ep.inputs]


class Task(ABC):
    name = "?"
    # "digital" (clocked-digital-stream backend / Step model) or "analog" (timed-analog-measurement backend)
    kind = "digital"
    train_offset = 0  # training corpus seed = run seed + offset
    heldout_seed = 0

    def params(self) -> dict:
        return {}

    @abstractmethod
    def make_episodes(self, seed: int, split: str) -> list[Episode]: ...

    def episodes(self, split: str = "train", run_seed: int = 0) -> list[Episode]:
        seed = run_seed + self.train_offset if split == "train" else self.heldout_seed
        return self.make_episodes(seed, split)

    def stimulus(self, split: str, run_seed: int, generation: int = 0):
        """What the backend plays: digital tasks = the fixed episode list of the split (same every generation)."""
        key = (split, run_seed)
        cache = self.__dict__.setdefault("_stim_cache", {})
        if key not in cache:
            cache[key] = self.episodes(split, run_seed)
        return cache[key]

    def score_evaluation(self, stimulus, evaluation) -> Score:
        return self.score(stimulus, evaluation.outs, evaluation.trace)

    def heldout_evaluation(self, stimulus, evaluation) -> Score:
        return self.heldout_score(stimulus, evaluation.outs)

    def score(self, episodes, outs, trace=None) -> Score:
        """Default: pooled balanced accuracy of the output over the scored cycles."""
        ba = balanced_accuracy(scored_pairs(episodes, outs))
        return Score(ba, {"balanced_accuracy": ba})

    def heldout_score(self, episodes, outs) -> Score:
        ba = balanced_accuracy(scored_pairs(episodes, outs))
        return Score(ba, {"balanced_accuracy": ba})

    def solved(self, heldout: Score) -> bool:
        return heldout.metrics.get("balanced_accuracy", heldout.fitness) >= 0.95
