"""The task plugin API: what every task provides, and the shared scoring helpers.

A task supplies a **stimulus** for a split — ``train`` (used for selection) or ``heldout`` (used only to decide
whether the task is solved) — and **scores** what a circuit produced. For digital tasks the stimulus is a list of
episodes: an input bit stream, the target output per cycle, and a mask of which cycles are scored (the first
cycles after a change are often unscored warm-up). Episodes are played back to back in one stream: registers start
at zero once, at configuration, and their state carries over between episodes (decision 9 in
docs/decisions/0001-bgm-v1.md: zero start now, other start states later). Analog and frequency tasks override
``stimulus`` with a measurement plan for the firmware instead.

Register a task with ``@register_task("name")``; ``get_task(name, **params)`` builds it."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

TASKS: dict[str, type[Task]] = {}


def register_task(name: str):
    """Class decorator: register a task under ``name`` so a config can select it."""

    def deco(cls):
        """Store the class in the registry and give it its name."""
        cls.name = name
        TASKS[name] = cls
        return cls

    return deco


def get_task(name: str, **params) -> Task:
    """Create the task registered under ``name`` with the config's ``params``."""
    if name not in TASKS:
        raise KeyError(f"unknown task {name!r}; known: {sorted(TASKS)}")
    return TASKS[name](**params)


@dataclass
class Episode:
    """One stretch of a digital stimulus: ``inputs`` (one bit per cycle), ``targets`` (the desired output per cycle),
    ``mask`` (which cycles count for the score) and free-form ``meta`` (e.g. a register reset flag)."""

    inputs: list[int]
    targets: list[int]
    mask: list[bool]
    meta: dict = field(default_factory=dict)


@dataclass
class Score:
    """The result of scoring one evaluation: ``fitness`` (what selection maximises) and ``metrics`` (everything else
    worth recording, e.g. balanced accuracy)."""

    fitness: float  # selection objective (higher is better)
    metrics: dict = field(default_factory=dict)  # balanced accuracy, rates, ...


def balanced_accuracy(pairs) -> float:
    """Balanced accuracy of (target, output) pairs: the mean of the hit rate on target-1 cycles and on target-0
    cycles, 0.5 * (TPR + TNR); a class with no samples counts 0.5. Why: a circuit that outputs a constant scores
    0.5 however unbalanced the targets are, so it cannot win by always answering the more frequent value."""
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
    """(target, output) for every scored cycle of every episode, cutting the one output stream into the episodes."""
    k = 0
    for ep in episodes:
        o = outs[k : k + len(ep.inputs)]
        k += len(ep.inputs)
        for t, m in enumerate(ep.mask):
            if m:
                yield ep.targets[t], o[t]


def concat_inputs(episodes) -> list[int]:
    """All episodes' input bits as one stream (as the backend plays them)."""
    return [b for ep in episodes for b in ep.inputs]


class Task(ABC):
    """Base class of all tasks. A subclass sets ``kind`` (which backends can run it), its seed offsets, implements
    ``make_episodes`` and may override scoring and ``solved``."""

    name = "?"
    # "digital" (clocked-digital-stream backend / Step model) or "analog" (timed-analog-measurement backend)
    kind = "digital"
    train_offset = 0  # training corpus seed = run seed + offset
    heldout_seed = 0

    def params(self) -> dict:
        """The task's parameters as a dict (recorded in the run log and used to look up reference circuits)."""
        return {}

    @abstractmethod
    def make_episodes(self, seed: int, split: str) -> list[Episode]:
        """Build the episodes of a split from a seed (subclasses implement)."""
        ...

    def episodes(self, split: str = "train", run_seed: int = 0) -> list[Episode]:
        """The episodes of a split: training episodes depend on the run seed (+ the task's offset), the held-out
        episodes use the task's fixed held-out seed — the same for every run, so held-out results are comparable
        across runs."""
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
        """Score one backend evaluation of the training stimulus (default: ``score`` on its output bits)."""
        return self.score(stimulus, evaluation.outs, evaluation.trace)

    def heldout_evaluation(self, stimulus, evaluation) -> Score:
        """Score one evaluation of the held-out stimulus (default: ``heldout_score``)."""
        return self.heldout_score(stimulus, evaluation.outs)

    def score(self, episodes, outs, trace=None) -> Score:
        """Default: pooled balanced accuracy of the output over the scored cycles."""
        ba = balanced_accuracy(scored_pairs(episodes, outs))
        return Score(ba, {"balanced_accuracy": ba})

    def heldout_score(self, episodes, outs) -> Score:
        """Held-out score: pooled balanced accuracy over the scored cycles."""
        ba = balanced_accuracy(scored_pairs(episodes, outs))
        return Score(ba, {"balanced_accuracy": ba})

    def solved(self, heldout: Score) -> bool:
        """Whether a held-out score counts as solving the task (default: balanced accuracy at least 0.95)."""
        return heldout.metrics.get("balanced_accuracy", heldout.fitness) >= 0.95
