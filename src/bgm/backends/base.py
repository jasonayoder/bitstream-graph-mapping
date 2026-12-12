"""Evaluation backends: genomes -> sampled outputs (+ optional traces).

``evaluate(genomes, episodes, need_trace=False) -> list[Evaluation]``. The scheduler turns outputs into task scores
and descriptors. Backends: ``sim`` (Step model), ``stream`` (iCEFARM stream firmware, M6), ``tone`` (analog, M6).
"""

from __future__ import annotations

from dataclasses import dataclass, field

BACKENDS: dict = {}
# Former backend names (before 2026-12-12, WORKLOG item 2: backends and iCEFARM states were renamed after their
# firmware). Old configs and run directories keep working: the names are translated on load and in get_backend.
BACKEND_ALIASES = {"tone": "timed-analog-measurement", "stream": "clocked-digital-stream"}


def canonical_backend(name: str) -> str:
    """The current name of a backend, translating a former name ("tone", "stream") — so configs written before the
    rename still load and resume."""
    return BACKEND_ALIASES.get(name, name)


def register_backend(name):
    def deco(cls):
        cls.name = name
        BACKENDS[name] = cls
        return cls

    return deco


def get_backend(name, **kw):
    """Create the backend registered under `name` (a former name is translated, see BACKEND_ALIASES)."""
    name = canonical_backend(name)
    if name not in BACKENDS:
        raise KeyError(f"unknown backend {name!r}; known: {sorted(BACKENDS)} (former names: {sorted(BACKEND_ALIASES)})")
    return BACKENDS[name](**kw)


@dataclass
class Evaluation:
    outs: list[int] | None
    trace: list | None = None
    ok: bool = True
    info: dict = field(default_factory=dict)
