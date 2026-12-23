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


# ---- uneven bins for slow oscillators (WORKLOG item 19). An archive axis splits its range into equal bins, so these
# descriptors return a BIN INDEX + 0.5; with ``dims`` equal to the number of bins, every archive bin is one of them.
FREQ_BIN_EDGES = (
    [3.0 + 0.05 * i for i in range(20)]  # 1-10 kHz: 0.05-decade bins (x1.12), 20 bins
    + [4.0 + 0.1 * i for i in range(10)]  # 10-100 kHz: 0.1-decade bins (x1.26), 10 bins
    + [5.0, 5.5, 6.0]  # 100 kHz - 3.16 MHz: 0.5-decade bins, 3 bins
    + [6.5]  # above 3.16 MHz: one bin
)  # lower edges (log10 Hz) of the 34 bins


@register_descriptor("freq_bin_slow", (0.0, float(len(FREQ_BIN_EDGES))), needs=("metrics",))
def _freq_bin_slow(ctx):
    """Frequency bin with fine bins at the slow end (34 bins, use ``dims`` 34): 1-10 kHz in 0.05-decade bins (0-19),
    10-100 kHz in 0.1-decade bins (20-29), 100 kHz-3.16 MHz in 0.5-decade bins (30-32), everything above 3.16 MHz in
    bin 33. Returns the bin index + 0.5; a dead or sub-1-kHz circuit returns 0.5 (it is not archived: its objective is
    below ``threshold_min``)."""
    import bisect
    import math

    f = float(ctx.extra.get("f_mean_hz", 0.0))
    if f <= 0:
        return 0.5
    i = bisect.bisect_right(FREQ_BIN_EDGES, math.log10(f) + 1e-12) - 1
    return max(0, min(i, len(FREQ_BIN_EDGES) - 1)) + 0.5


def largest_loop_tangle(ph) -> int:
    """Size of the largest strongly connected component (a set of nodes that all feed back to each other) among the
    nodes wired into the output: 0 if the output's cone has no feedback loop, 1 for a node that feeds itself."""
    cone = ph.reachable_from_outputs()
    succ = {k: [] for k in cone}
    for k in cone:
        for s in ph.nodes[k].inputs:
            if s[0] == "node" and s[1] in cone:
                succ[s[1]].append(k)  # edge source -> node
    index, low, stack, on, best, counter = {}, {}, [], set(), 0, [0]

    def strong(v):
        """Tarjan's algorithm (iterative depth is at most 64 nodes here, so recursion is safe)."""
        nonlocal best
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in succ[v]:
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            loop = len(comp) > 1 or v in succ[v]
            if loop:
                best = max(best, len(comp))

    for v in cone:
        if v not in index:
            strong(v)
    return best


@register_descriptor("loop_tangle", (0.0, 8.0))
def _loop_tangle(ctx):
    """Size of the output's loop tangle — the largest set of nodes in the output's cone that all feed back to each
    other (largest strongly connected component) — in 8 doubling bins (use ``dims`` 8): 0 none, 1, 2, 3-4, 5-8, 9-16,
    17-32, 33-64 nodes. Returns the bin index + 0.5. Genotype-based. A long ring oscillator has a large tangle, and a
    steady oscillator's frequency falls with the length of its loop."""
    n = largest_loop_tangle(ctx.phenotype)
    i = 0 if n == 0 else min(7, 1 + (n - 1).bit_length())  # 1 -> 1, 2 -> 2, 3-4 -> 3, 5-8 -> 4, ..., 33-64 -> 7
    return i + 0.5


@register_descriptor("loop_tangle11", (0.0, 11.0))
def _loop_tangle11(ctx):
    """``loop_tangle`` for large fabrics (the full 22 × 30 grid has 660 nodes): the size of the output's loop tangle
    in 11 doubling bins (use ``dims`` 11): 0 none, 1, 2, 3-4, 5-8, 9-16, 17-32, 33-64, 65-128, 129-256, 257 and more
    nodes. Returns the bin index + 0.5. Genotype-based."""
    n = largest_loop_tangle(ctx.phenotype)
    return (0 if n == 0 else min(10, 1 + (n - 1).bit_length())) + 0.5


FREQ_BIN_EDGES_56 = [3.0 + 0.05 * i for i in range(20)] + [4.0 + 0.1 * i for i in range(36)]  # 1-10 kHz: 0.05 decade;
# 10 kHz - 40 MHz: 0.1 decade (the pilot showed that one coarse top bin leaves no stepping stones; WORKLOG item 19)


@register_descriptor("freq_bin_slow56", (0.0, float(len(FREQ_BIN_EDGES_56))), needs=("metrics",))
def _freq_bin_slow56(ctx):
    """Frequency bin, fine at the slow end and stepped all the way up (56 bins, use ``dims`` 56): 1-10 kHz in
    0.05-decade bins (0-19), 10 kHz-40 MHz in 0.1-decade bins (20-55; above 40 MHz shares bin 55). Returns the bin
    index + 0.5; a dead or sub-1-kHz circuit returns 0.5 (not archived: objective below ``threshold_min``)."""
    import bisect
    import math

    f = float(ctx.extra.get("f_mean_hz", 0.0))
    if f <= 0:
        return 0.5
    i = bisect.bisect_right(FREQ_BIN_EDGES_56, math.log10(f) + 1e-12) - 1
    return max(0, min(i, len(FREQ_BIN_EDGES_56) - 1)) + 0.5
