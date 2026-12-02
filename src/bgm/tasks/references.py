"""Hand-built reference circuits (controls): genomes that solve a task on a given mode, if known."""

from __future__ import annotations


def far_corner_gene(mode) -> list[int] | None:
    """Pin gene selecting node (W-1, H-1): Gray(15) = 1000 for both fields."""
    return [1, 0, 0, 0, 1, 0, 0, 0] if getattr(mode, "output", "fixed") == "pin_gene" else None


def delay_line(mode, d: int = 8) -> list[int]:
    """Path along row 0 and the last column from the input node (0, 0); the first d + 1 nodes after the input are
    registered (output = x(t - d) with sampling after the edge)."""
    if mode.name not in ("twoin", "onein", "zigzag", "alt4") or mode.in_node != (0, 0):
        raise NotImplementedError("delay-line reference: grid modes with the input at (0, 0)")
    path = [(u, 0) for u in range(mode.W)] + [(mode.W - 1, v) for v in range(1, mode.H)]
    if len(path) - 1 < d + 1:
        raise ValueError("grid too small for this delay")
    return mode.path_genome(path, regs=range(1, d + 2), pin_gene=far_corner_gene(mode))


REFERENCES = {"delay-line": delay_line}


def reference(task, mode) -> list[int] | None:
    fn = REFERENCES.get(task.name)
    if fn is None:
        return None
    try:
        return fn(mode, **task.params())
    except (NotImplementedError, ValueError):
        return None
