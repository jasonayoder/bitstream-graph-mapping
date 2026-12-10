"""Oscillation measures for one signal sampled at a fixed step."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Oscillation:
    period: float  # mean time between upward mid-level crossings; 0 if fewer than two crossings
    amplitude: float  # max - min over the window
    cycles: int  # number of full periods measured
    crossings: list[float]  # crossing times


def measure(x: list[float], dt: float, start: int = 0) -> Oscillation:
    """Period and amplitude of x[start:], from upward crossings of the mid level (linear interpolation)."""
    w = x[start:]
    lo, hi = min(w), max(w)
    mid = (lo + hi) / 2
    t = []
    for i in range(1, len(w)):
        a, b = w[i - 1], w[i]
        if a < mid <= b:
            t.append((start + i - 1 + (mid - a) / (b - a)) * dt)
    if len(t) < 2:
        return Oscillation(0.0, hi - lo, 0, t)
    return Oscillation((t[-1] - t[0]) / (len(t) - 1), hi - lo, len(t) - 1, t)
