#!/usr/bin/env python3
"""One picture of several searches: the best network so far against the number of measurements (no board needed).

    .venv312/bin/python pulse_decay/compare_evolve.py <picture.png> "<label>=<search folder>" …
        [--ref "<label>=<search folder>" …]

Why (WORKLOG item 30): ``analyze_evolve.py`` draws one search. Whether one substrate or setting gets a search
further than another shows only when their progress is drawn on one axis, at equal numbers of measurements (the
unit of cost on the chip). The first two searches are drawn in colour; searches given after ``--ref`` are drawn as
thin grey lines for reference (for example searches over networks built one by one, next to searches over the
configurations of one bitstream). The score of a measurement is its ``score`` (or, in logs written before
2026-12-31 23:40, the sum of its strict capacities); a network measured several times counts with its mean, as in
the search itself."""

from __future__ import annotations

import collections
import json
import os
import sys


def best_so_far(folder: str) -> list[float]:
    """Per measurement of the search in ``folder`` (its ``log.jsonl``): the highest mean score of any network so
    far."""
    scores, out = collections.defaultdict(list), []
    for line in open(os.path.join(folder, "log.jsonl")):
        r = json.loads(line)
        scores[r["name"]].append(r["score"] if "score" in r else sum(r["strict"]))
        out.append(max(sum(v) / len(v) for v in scores.values()))
    return out


def main() -> int:
    """Draw the picture."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    args = sys.argv[2:]
    cut = args.index("--ref") if "--ref" in args else len(args)
    main_runs = [a.split("=", 1) for a in args[:cut]]
    ref_runs = [a.split("=", 1) for a in args[cut + 1 :]]
    colours = ("#2A78D6", "#EB6834")  # checked with the palette validator (colour-blind separation, contrast)
    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=150)
    for (label, folder), ls in zip(ref_runs, ("--", ":")):
        y = best_so_far(folder)
        ax.plot(range(1, len(y) + 1), y, ls, lw=1.3, color="#7C8594", label=label)
    for (label, folder), col in zip(main_runs, colours):
        y = best_so_far(folder)
        ax.plot(range(1, len(y) + 1), y, "-", lw=2.2, color=col, label=label)
        ax.annotate(f"{y[-1]:.1f}", (len(y), y[-1]), xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=9, color="#14213D")  # fmt: skip
    ax.set_ylim(0, None)
    ax.set_xlabel("measurements on the chip")
    ax.set_ylabel("strict processing capacity of the best network so far")
    ax.set_title("Searches over reservoir wirings compared at equal numbers of measurements", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    ax.grid(axis="y", color="#E3E6EB", lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(sys.argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
