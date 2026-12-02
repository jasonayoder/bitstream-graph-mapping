"""Evaluation backends: genomes -> sampled outputs (+ optional traces).

``evaluate(genomes, episodes, need_trace=False) -> list[Evaluation]``. The scheduler turns outputs into task scores
and descriptors. Backends: ``sim`` (Step model), ``stream`` (iCEFARM stream firmware, M6), ``tone`` (analog, M6).
"""

from __future__ import annotations

from dataclasses import dataclass, field

BACKENDS: dict = {}


def register_backend(name):
    def deco(cls):
        cls.name = name
        BACKENDS[name] = cls
        return cls

    return deco


def get_backend(name, **kw):
    if name not in BACKENDS:
        raise KeyError(f"unknown backend {name!r}; known: {sorted(BACKENDS)}")
    return BACKENDS[name](**kw)


@dataclass
class Evaluation:
    outs: list[int] | None
    trace: list | None = None
    ok: bool = True
    info: dict = field(default_factory=dict)
