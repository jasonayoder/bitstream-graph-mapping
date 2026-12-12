"""Behaviour descriptors for quality-diversity runs: the registry and the built-in descriptors.

A descriptor maps one evaluated circuit to a number in a declared range that says *how* it behaves (not how well).
Quality-diversity algorithms use one descriptor per archive axis. New descriptors are added with a decorator::

    @register_descriptor("toggle_rate", (0.0, 1.0), needs=("outs",))
    def toggle_rate(ctx): ...

``needs`` says what the descriptor reads from the ``Context``: ``phenotype`` (the decoded circuit; always
available), ``outs`` (the sampled output bits of the training stimulus), ``trace`` (every node's value per cycle;
simulator only) or ``metrics`` (the task's score metrics, e.g. the measured frequency). The config check uses it
to refuse descriptors that a backend or task cannot supply. (Decision 12 in docs/decisions/0001-bgm-v1.md:
descriptors are a registry chosen in the config, with declared ranges.)"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Descriptor:
    """A registered descriptor: its name, its value range (values are clamped into it), the function computing it,
    what it needs from the context, and its documentation (the function's docstring)."""

    name: str
    range: tuple[float, float]
    fn: Callable
    needs: tuple[str, ...] = ("phenotype",)
    doc: str = ""


DESCRIPTORS: dict[str, Descriptor] = {}


def register_descriptor(name, range, needs=("phenotype",)):
    """Decorator: register a function ``fn(ctx) -> float`` as the descriptor ``name`` with its value ``range`` and
    ``needs``."""

    def deco(fn):
        """Store the function in the registry (its docstring becomes the descriptor's documentation)."""
        DESCRIPTORS[name] = Descriptor(name, tuple(range), fn, tuple(needs), (fn.__doc__ or "").strip())
        return fn

    return deco


def get_descriptors(names) -> list[Descriptor]:
    """The descriptors with these names, in order (one per archive axis); unknown names raise KeyError."""
    missing = [n for n in names if n not in DESCRIPTORS]
    if missing:
        raise KeyError(f"unknown descriptors {missing}; known: {sorted(DESCRIPTORS)}")
    return [DESCRIPTORS[n] for n in names]


@dataclass
class Context:
    """Everything a descriptor may read about one evaluation: the decoded phenotype, the sampled outputs, the
    per-node trace (simulator), the episodes of the stimulus, and ``extra`` (the task's score metrics)."""

    phenotype: Any
    outs: list | None = None
    trace: list | None = None
    episodes: list | None = None
    extra: dict = field(default_factory=dict)


def compute(descs, ctx: Context) -> list[float]:
    """Compute each descriptor for one evaluation and clamp it into its declared range (an archive cannot place
    values outside its axes)."""
    out = []
    for d in descs:
        v = float(d.fn(ctx))
        lo, hi = d.range
        out.append(min(max(v, lo), hi))
    return out


@register_descriptor("toggle_rate", (0.0, 1.0), needs=("outs",))
def _toggle_rate(ctx):
    """Fraction of cycles on which the output changes."""
    o = ctx.outs
    return sum(a != b for a, b in zip(o, o[1:])) / max(1, len(o) - 1)


@register_descriptor("duty", (0.0, 1.0), needs=("outs",))
def _duty(ctx):
    """Fraction of cycles with output 1."""
    return sum(ctx.outs) / max(1, len(ctx.outs))


@register_descriptor("registered_fraction", (0.0, 1.0))
def _registered_fraction(ctx):
    """Fraction of nodes that are registered."""
    n = ctx.phenotype.nodes
    return sum(1 for x in n.values() if x.reg) / max(1, len(n))


@register_descriptor("active_fraction", (0.0, 1.0))
def _active_fraction(ctx):
    """Fraction of nodes the output depends on (structurally)."""
    return len(ctx.phenotype.reachable_from_outputs()) / max(1, len(ctx.phenotype.nodes))


@register_descriptor("active_registered_fraction", (0.0, 1.0))
def _active_registered(ctx):
    """Fraction of the output's cone that is registered."""
    act = ctx.phenotype.reachable_from_outputs()
    return sum(1 for k in act if ctx.phenotype.nodes[k].reg) / max(1, len(act))


@register_descriptor("comb_loops", (0.0, 1.0))
def _comb_loops(ctx):
    """1 if the phenotype has a combinational (unregistered) loop."""
    return float(ctx.phenotype.combinational_loops())


@register_descriptor("node_activity", (0.0, 1.0), needs=("trace",))
def _node_activity(ctx):
    """Mean toggle rate over all nodes (sim traces)."""
    tr = ctx.trace
    if not tr or len(tr) < 2:
        return 0.0
    n = len(tr[0])
    ch = sum(1 for a, b in zip(tr, tr[1:]) for i in range(n) if a[i] != b[i])
    return ch / (n * (len(tr) - 1))


# ---- oscillation / free-running circuits (tasks of kind "freq": the task's score metrics are in ``ctx.extra``)
@register_descriptor("log_freq", (3.0, 7.6), needs=("metrics",))
def _log_freq(ctx):
    """log10 of the mean output frequency in Hz (rising edges per second over the scored windows); linear bins of this
    value are LOGARITHMIC frequency bins (0.1 decade = x1.26). A dead circuit returns the lower bound (not archived:
    its objective is below the archive's threshold_min)."""
    import math

    f = float(ctx.extra.get("f_mean_hz", 0.0))
    return math.log10(f) if f > 0 else 3.0


@register_descriptor("log_spread", (-4.0, 2.0), needs=("metrics",))
def _log_spread(ctx):
    """log10 of the window-to-window frequency spread (max/min - 1) of one evaluation."""
    import math

    s = float(ctx.extra.get("spread", 0.0))
    return math.log10(s) if 0 < s < float("inf") else -4.0


@register_descriptor("cone_size", (0.5, 16.5))
def _cone_size(ctx):
    """Number of nodes in the output's STRUCTURAL cone (everything wired into the output, dead branches included; values
    above 16 share the last bin). Genotype-based: no hardware measurement. Chosen over the functional core size because
    the core size correlates strongly with the instability of the oscillation (r = 0.75 on 4,213 hardware circuits;
    the cone r = 0.34)
    and would be redundant with a consistency objective."""
    return float(len(ctx.phenotype.reachable_from_outputs()))
