#!/usr/bin/env python3
"""How fast a quality-diversity run fills its grid: share of occupied cells against the number of circuits generated.

    .venv312/bin/python tools/analysis/qd_coverage.py <out.png> <run folder> [<run folder> ...]

Why (WORKLOG item 19): the map-initialization study compares ways of populating a MAP-Elites grid, starting with pure
random sampling. A cell counts as occupied once any circuit that would enter the archive (objective above the run's
``threshold_min``) has landed there — for pure random sampling this is exactly the archive's occupancy. Reads each
run's ``config.yaml`` (grid ``dims``, ``threshold_min``) and ``evaluations.jsonl`` (the ``measures`` of every circuit,
in order). One line per run, labelled with the board letter; a dashed line marks the cells a random circuit can reach
at all on this grid, stated in the title (from the PC-side loop-tangle frequencies of random genomes: no oscillator
without a loop, and tangles above 16 nodes never occur). Prints a table of final coverage per board."""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slow_osc_features import board_letters  # noqa: E402


def curve(run):
    """(circuits generated, occupied cells after each, total cells) for one run."""
    import yaml

    cfg = yaml.safe_load(open(os.path.join(run, "config.yaml")))
    p = cfg["algorithm"]["params"]
    dims, tmin = p["dims"], p.get("threshold_min", 0.0)
    occupied, ys = set(), []
    for line in open(os.path.join(run, "evaluations.jsonl")):
        e = json.loads(line)
        if e["fitness"] > (tmin if tmin is not None else float("-inf")):
            occupied.add(tuple(min(int(v), d - 1) for v, d in zip(e["measures"], dims)))  # measures are bin index + 0.5
        ys.append(len(occupied))
    total = 1
    for d in dims:
        total *= d
    return ys, total, dims


def main() -> int:
    """Draw the coverage curves and print the final coverage per board."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out, runs = sys.argv[1], sorted(sys.argv[2:])
    letters = board_letters()
    data = []
    for r in runs:
        ys, total, dims = curve(r)
        data.append((letters.get(r.rstrip("/")[-6:], r[-6:]), ys, total, dims))
    total, dims = data[0][2], data[0][3]
    reachable = dims[0] * 4 if dims[1] == 8 else None  # tangle bins 1, 2, 3-4, 5-8 (9-16 at 0.08 %, others never)
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    ink, muted, grid = "#14213D", "#5F6878", "#E4E1D8"
    order = sorted(data, key=lambda d: -d[1][-1])
    top = {order[0][0], order[1][0]}
    ends = []
    for b, ys, _, _ in data:
        pct = [100 * y / total for y in ys]
        hi = b in top
        ax.plot(range(1, len(pct) + 1), pct, lw=2.2 if hi else 1.4, color="#2A78D6" if hi else "#9AA3B2",
                zorder=3 if hi else 2)  # fmt: skip
        ends.append([pct[-1], len(pct), b, hi])
    ymax = max(100 * d[1][-1] / total for d in data) * 1.35 + 1
    gap = 0.045 * ymax  # keep end labels apart (in % units)
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
    for (y, n, b, hi), (_, ys, _, _) in zip(ends, sorted(data, key=lambda d: d[1][-1])):
        ax.text(n * 1.01, y, f"{b}  {100 * ys[-1] / total:.1f} %", va="center", fontsize=10,
                color=ink if hi else muted)  # fmt: skip
    note = (f"; a random circuit can reach at most {100 * reachable / total:.0f} % (loops of 1–8 nodes)"
            if reachable else "")  # fmt: skip
    ax.set_xlabel("circuits generated (random genomes, one board each)", color=ink)
    ax.set_ylabel(f"occupied cells (% of {total})", color=ink)
    ax.set_title(f"Pure random sampling: how much of the {dims[0]} × {dims[1]} grid it fills{note}", loc="left",
                 color=ink, fontsize=11)  # fmt: skip
    ax.set_ylim(0, ymax)
    ax.grid(axis="y", color=grid, lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlim(0, max(len(d[1]) for d in data) * 1.12)
    fig.tight_layout()
    fig.savefig(out)
    print("| Board | Circuits | Occupied cells | % of grid |")
    print("|---|---|---|---|")
    for b, ys, tot, _ in sorted(data):
        print(f"| {b} | {len(ys):,} | {ys[-1]} | {100 * ys[-1] / tot:.1f} % |")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
