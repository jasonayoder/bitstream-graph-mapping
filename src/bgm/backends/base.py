"""Evaluation backends: the common interface and the registry.

A backend answers one question: *what did these circuits do?* ``evaluate(genomes, stimulus, need_trace=False)``
returns one ``Evaluation`` per genome — the sampled output bits (digital tasks) or the measurements in ``info``
(analog and frequency tasks). The runner turns them into fitness (task) and behaviour measures (descriptors).
Backends: ``sim`` (the software model, ``backends/sim.py``) and, on real boards through iCEFARM,
``clocked-digital-stream``, ``timed-analog-measurement`` and ``varmax`` (``backends/icefarm.py``)."""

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
    """Class decorator: register a backend under ``name`` so a config can select it (``backend: {name: ...}``)."""

    def deco(cls):
        """Store the class in the registry and give it its name."""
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
    """The result of evaluating one genome. ``outs``: the sampled output bits, one per clock cycle (None when the
    backend reports measurements instead); ``trace``: every node's value in every cycle (simulator only, when
    requested); ``ok``: False if the evaluation failed (the runner then stops — a missing result must never be
    scored); ``info``: everything else the backend measured or knows (board serial, convergence, segments, windows,
    ...)."""

    outs: list[int] | None
    trace: list | None = None
    ok: bool = True
    info: dict = field(default_factory=dict)
