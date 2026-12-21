#!/usr/bin/env python3
"""The 4-day QD study of the slow-oscillator map: coverage curves and tables per day and arm (no boards needed).

    .venv312/bin/python tools/analysis/qd4_study.py <out folder> [--days 1,2]

Why (WORKLOG item 19): the user asked for "a plan to use them for the next 4 days that will help capture useful data
on what is most effective" for MAP-Elites on the slow-oscillator map. Each day's arms (``configs/qd4/day<N>/
order.txt``) ran one after another on boards A–F and I (run folders ``runs/<date>_hw-qd4-d<N>-<arm>-<board>``).
Coverage here is what the archive holds (``elites`` in ``generations.jsonl``): with re-measurement on, an elite that
re-measures worse can be replaced or move, so this is the map after re-measurement, not every cell ever touched.
Writes:

- ``coverage.png``: left, the share of the 448 cells held against circuits measured, mean of the boards per arm
  (shaded: range over boards for the main arms); right, the final share of every board per arm (dots, bar = mean);
- ``report.md``: per arm the coverage at 1,000 / 3,000 / 7,500 / 14,800 / 29,700 circuits, at the end, the range over
  boards, the new cells over the last 2,000 circuits (still rising?), circuits measured, re-measurements and
  elites that moved or dropped, and a per-board table."""

from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from slow_osc_features import board_letters  # noqa: E402

CELLS = 448
POINTS = (1000, 3000, 7500, 14800, 29700)
COLORS = {"random": "#9AA3B2", "gate_loops": "#EB6834", "loop_readout": "#6FA8E8", "mixed": "#1B9E77",
          "control": "#14213D", "flips8": "#B5446E", "nocx": "#7570B3", "flips1": "#C9A227",
          "flips3": "#EB6834"}  # fmt: skip


def runs(day, arm):
    """{board letter: generations (list of dicts)} of one arm."""
    letters = board_letters()
    out = {}
    for d in sorted(glob.glob(os.path.join(ROOT, "runs", f"*_hw-qd4-d{day}-{arm.replace('_', '-')}-??????"))):
        f = os.path.join(d, "generations.jsonl")
        if os.path.exists(f):
            out[letters.get(d[-6:], d[-6:])] = [json.loads(x) for x in open(f)]
    return out


def held_at(gens, n):
    """Cells held by the archive once ``n`` circuits were measured (the last value if the run is shorter)."""
    for g in gens:
        if g["evaluations"] >= n:
            return g["elites"]
    return gens[-1]["elites"]


def main() -> int:
    """Read the days' arms, write report.md and coverage.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--days", default="1,2")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    arms = []
    for day in a.days.split(","):
        for arm in open(os.path.join(ROOT, "configs", "qd4", f"day{day}", "order.txt")).read().split():
            r = runs(day, arm)
            if r:
                arms.append((day, arm, r))
    boards = sorted({b for _, _, r in arms for b in r})
    lines = ["# 4-day QD study of the slow-oscillator map: coverage per arm", "",
             "Share of the 448 map cells held by the archive (after re-measurement), mean of the boards; the range is "
             "over boards at the end. Measurements = new circuits + re-measured elites (the boards' time budget). "
             "'Last 2,000' = cells gained over the last 2,000 measurements (still rising?). Re-measured, moved and "
             "dropped elites are per board.", "",
             "| Day | Arm | Boards | Measurements per board | " + " | ".join(f"At {n:,}" for n in POINTS) +
             " | At the end | Range | Last 2,000 | Re-measured | Moved / dropped |",
             "|---|---|---|---|" + "---|" * len(POINTS) + "---|---|---|---|---|"]  # fmt: skip
    for day, arm, r in arms:
        ev = statistics.mean(g[-1]["evaluations"] for g in r.values())
        pts = []
        for n in POINTS:
            pts.append(
                "—" if n > ev * 1.02 else f"{100 * statistics.mean(held_at(g, n) for g in r.values()) / CELLS:.1f} %"
            )
        fin = [g[-1]["elites"] for g in r.values()]
        last = statistics.mean(g[-1]["elites"] - held_at(g, g[-1]["evaluations"] - 2000) for g in r.values())
        rem = statistics.mean(g[-1].get("remeasured", 0) for g in r.values())  # the counters are cumulative
        mov = statistics.mean(g[-1].get("moved", 0) for g in r.values())
        drop = statistics.mean(g[-1].get("dropped", 0) for g in r.values())
        lines.append(f"| {day} | {arm} | {len(r)} | {ev:,.0f} | " + " | ".join(pts) +
                     f" | **{100 * statistics.mean(fin) / CELLS:.1f} %** | {100 * min(fin) / CELLS:.0f}–"
                     f"{100 * max(fin) / CELLS:.0f} % | +{last:.1f} cells | {rem:,.0f} | "
                     f"{mov:,.0f} / {drop:,.0f} |")  # fmt: skip
    lines += ["", "**At the end, per board (% of the 448 cells):**", "", "| Day | Arm | " + " | ".join(boards) + " |",
              "|---|---|" + "---|" * len(boards)]  # fmt: skip
    for day, arm, r in arms:
        lines.append(f"| {day} | {arm} | " + " | ".join(
            f"{100 * r[b][-1]['elites'] / CELLS:.1f}" if b in r else "—" for b in boards) + " |")  # fmt: skip
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

    ink, grid = "#14213D", "#E4E1D8"
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6), dpi=150, gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    for day, arm, r in arms:
        n = int(min(g[-1]["evaluations"] for g in r.values()))
        xs = list(range(0, n + 1, 250))
        per = [[100 * held_at(g, x) / CELLS for x in xs] for g in r.values()]
        mean = [statistics.mean(v) for v in zip(*per)]
        col = COLORS.get(arm, "#5F6878")
        ls = "-" if day == a.days.split(",")[-1] or len(a.days.split(",")) == 1 else "--"
        end = 100 * statistics.mean(g[-1]["elites"] for g in r.values()) / CELLS
        label = f"day {day} {arm}  {end:.1f} %"  # the table's end value (the curve stops at the shortest board)
        ax.plot(xs, mean, color=col, lw=2.2 if arm == "gate_loops" else 1.5, ls=ls, label=label)
        if arm == "gate_loops" and day == a.days.split(",")[-1]:
            ax.fill_between(xs, [min(v) for v in zip(*per)], [max(v) for v in zip(*per)], color=col, alpha=0.12, lw=0)
    ax.set_xlabel("measurements per board (new circuits + re-measured elites)", color=ink)
    ax.set_ylabel("map cells held (% of 448), mean of boards", color=ink)
    days = a.days.split(",")
    title = "Coverage against measurements"
    if len(days) > 1:
        title += f" (dashed: day {days[0]}, solid: day {days[-1]})"
    title += f"\nshaded: day {days[-1]} gate_loops, range over boards"
    ax.set_title(title, loc="left", color=ink, fontsize=10.5)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    ax = axes[1]
    for i, (_day, arm, r) in enumerate(arms):
        vals = [100 * g[-1]["elites"] / CELLS for g in r.values()]
        col = COLORS.get(arm, "#5F6878")
        ax.scatter([i] * len(vals), vals, color=col, s=22, alpha=0.85, zorder=3)
        ax.plot([i - 0.3, i + 0.3], [statistics.mean(vals)] * 2, color=col, lw=2)
    ax.set_xticks(range(len(arms)), [f"d{d} {arm}" for d, arm, _ in arms], rotation=40, ha="right", fontsize=8.5)
    ax.set_ylabel("map cells held at the end (%)", color=ink)
    ax.set_title("Each board at the end (bar = mean)", loc="left", color=ink, fontsize=11)
    for x in axes:
        x.grid(axis="y", color=grid, lw=0.8)
        x.set_ylim(bottom=0)
        for sp in ("top", "right"):
            x.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(a.out, "coverage.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
