#!/usr/bin/env python3
"""Seed-generation study (study 2): ten generators of starting circuits against pure random genomes (no boards).

    .venv312/bin/python tools/analysis/seedgen_study.py <out folder>

Why (WORKLOG item 19): the user asked for "methods of generating the initial seeds without using existing ones" with
"NO ongoing running algorithm", run long enough that "each method can show if it is stalling and what that slope
looks like". Eleven arms ran on all nine boards on the night of 2026-12-17/18 (``configs/seedgen/``): ten generators
(``tools/studies/seed_pools.py --set generators``), each run measuring only its own pool, and a pure-random control,
1.2 hours each (~3,550 circuits per board). This reads every evaluation and writes:

- ``coverage.png``: left, occupied share of the 448 map cells against circuits generated (mean of nine boards) per
  arm (the random baseline of 2026-12-16 lies on the control's curve); right, the rate of new cells (per 1,000 circuits,
  over a sliding window of 500) — where each method stalls;
- ``report.md``: per arm the coverage at 1,000, 2,900 and the end, the range over boards, boards above tonight's
  random control on the same board, the end slope, the share of live circuits, map rows reached, boards reaching
  < 1 MHz / < 100 kHz.

Coverage counts any live circuit (objective > 0); steadiness is not reported because single measurements of slow
circuits proved unreliable (``results/2026-12-17_slow_candidates_remeasured``)."""

from __future__ import annotations

import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from seed_study import CELLS, read_run, runs_of  # noqa: E402
from slow_osc_features import board_letters  # noqa: E402

ARMS = (  # label, run-folder prefix (the date may be either night), colour
    ("random (control)", "2026-12-1?_hw-slow-osc-gen-random", "#14213D"),
    ("gate_loops", "2026-12-1?_hw-slow-osc-gen-gate-loops", "#EB6834"),
    ("biased", "2026-12-1?_hw-slow-osc-gen-biased", "#7570B3"),
    ("coupled", "2026-12-1?_hw-slow-osc-gen-coupled", "#1B9E77"),
    ("copy_heavy", "2026-12-1?_hw-slow-osc-gen-copy-heavy", "#C9A227"),
    ("self_loops", "2026-12-1?_hw-slow-osc-gen-self-loops", "#B5446E"),
    ("loop_readout", "2026-12-1?_hw-slow-osc-gen-loop-readout", "#6FA8E8"),
    ("stratified", "2026-12-1?_hw-slow-osc-gen-stratified", "#8C6D46"),
    ("sparse", "2026-12-1?_hw-slow-osc-gen-sparse", "#9AA3B2"),
    ("loops", "2026-12-1?_hw-slow-osc-gen-loops", "#2A78D6"),
    ("loops_bg", "2026-12-1?_hw-slow-osc-gen-loops-bg", "#3FA7A3"),
)
BASELINE = ("random 12-16 (1 h)", "2026-12-16_hw-slow-osc-random")


def curve(rows, n=None):
    """Occupied share (%) after each circuit."""
    occ, ys = set(), []
    for c, _, _ in rows[:n]:
        if c:
            occ.add(c)
        ys.append(100 * len(occ) / CELLS)
    return ys


def main() -> int:
    """Read all arms, write report.md and coverage.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    letters = board_letters()
    data = {lab: {letters[d[-6:]]: read_run(d) for d in runs_of(pre)} for lab, pre, _ in ARMS}
    base = {letters[d[-6:]]: read_run(d) for d in runs_of(BASELINE[1])}
    ctrl = data[ARMS[0][0]]
    boards = sorted(ctrl)

    def at(rows, k):
        return curve(rows, k)[-1] if rows else 0.0

    lines = ["# Seed-generation study: ten generators against pure random genomes", "",
             "Nine boards per arm, 1.2 hours each (~3,550 circuits per board), every circuit taken from the arm's "
             "generator (no mutation, no earlier circuits). Coverage = share of the 448 cells holding a live circuit, "
             "mean of nine boards. Slope = new cells per 1,000 circuits over the last 500 circuits.", "",
             "| Arm | At 1,000 | At 2,900 | At the end | Range at the end | Boards above the random control "
             "(same board, at the end) | End slope | Live circuits | Rows reached | Boards reaching < 1 MHz / "
             "< 100 kHz |", "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    summary = {}
    for lab, _, _ in ARMS:
        runs = data[lab]
        end = {b: at(r, None) for b, r in runs.items()}
        a1k = statistics.mean(at(r, 1000) for r in runs.values())
        a29 = statistics.mean(at(r, 2900) for r in runs.values())
        slope = statistics.mean((at(r, None) - at(r, len(r) - 500)) * 2 for r in runs.values())
        live = statistics.mean(sum(1 for c, _, _ in r if c) / len(r) for r in runs.values())
        rows_hit = sorted({c[1] for r in runs.values() for c, _, _ in r if c})
        mhz = sum(any(c and c[0] < 40 for c, _, _ in r) for r in runs.values())
        khz = sum(any(c and c[0] < 30 for c, _, _ in r) for r in runs.values())
        better = (
            "—"
            if lab.startswith("random")
            else f"{sum(end[b] > end_ctrl for b, end_ctrl in ((b, at(ctrl[b], None)) for b in boards))} of 9"
        )  # noqa: E501
        summary[lab] = statistics.mean(end.values())
        lines.append(f"| {lab} | {a1k:.1f} % | {a29:.1f} % | {statistics.mean(end.values()):.1f} % | "
                     f"{min(end.values()):.1f}–{max(end.values()):.1f} % | {better} | {slope:.2f} % | "
                     f"{100 * live:.0f} % | {', '.join(map(str, rows_hit))} | {mhz} / {khz} |")  # fmt: skip
    b29 = statistics.mean(at(r, 2900) for r in base.values())
    b1k = statistics.mean(at(r, 1000) for r in base.values())
    lines += ["", f"Reference: the random baseline of 2026-12-16 (1 hour, ~2,950 circuits): {b1k:.1f} % at 1,000, "
              f"{b29:.1f} % at 2,900 circuits.", "",
              "Rows: 0 = no loop, 1 = 1 node, 2 = 2, 3 = 3–4, 4 = 5–8, 5 = 9–16, 6 = 17–32, 7 = 33–64 nodes.", "",
              "**At the end, per board (% of the 448 cells):**", "", "| Arm | " + " | ".join(boards) + " |",
              "|---|" + "---|" * len(boards)]  # fmt: skip
    for lab, _, _ in ARMS:
        lines.append(f"| {lab} | " + " | ".join(f"{at(data[lab][b], None):.1f}" for b in boards) + " |")
    open(os.path.join(out, "report.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

    ink, grid = "#14213D", "#E4E1D8"
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.4), dpi=150, gridspec_kw={"width_ratios": [1.35, 1]})
    ends = []
    for lab, _, col in ARMS:
        runs = list(data[lab].values())
        n = min(len(r) for r in runs)
        mean = [statistics.mean(v) for v in zip(*(curve(r, n) for r in runs))]
        is_ctrl = lab.startswith("random")
        axes[0].plot(range(1, n + 1), mean, color=col, lw=2.4 if is_ctrl else 1.5, zorder=3 if is_ctrl else 2)
        ends.append([mean[-1], n, lab, col])
        rate = [(mean[i] - mean[i - 500]) * 2 for i in range(500, n, 25)]
        axes[1].plot(range(500, n, 25), rate, color=col, lw=2.2 if is_ctrl else 1.3)
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 0.75)
    for y, n_, lab, col in ends:
        axes[0].text(n_ * 1.01, y, f"{lab}  {summary[lab]:.1f} %", va="center", fontsize=8.5, color=col)
    axes[0].set_xlim(0, 3600 * 1.3)
    axes[0].set_xlabel("circuits generated (per board)", color=ink)
    axes[0].set_ylabel("occupied cells, mean of 9 boards (% of 448)", color=ink)
    axes[0].set_title("Coverage against circuits generated", loc="left", color=ink, fontsize=11)
    axes[1].set_xlabel("circuits generated (per board)", color=ink)
    axes[1].set_ylabel("new cells per 1,000 circuits (% of 448, last 500)", color=ink)
    axes[1].set_title("Rate of finding new cells (falls to 0 = stalled)", loc="left", color=ink, fontsize=11)
    axes[1].set_ylim(bottom=0)
    note = (
        "colours as on the left; random control in bold\n(the random baseline of 2026-12-16 matches\n"
        "the control: 7.3 % at 2,900 circuits)"
    )
    axes[1].text(0.98, 0.95, note, transform=axes[1].transAxes, ha="right", va="top", fontsize=8.5, color=ink)
    for a in axes:
        a.grid(axis="y", color=grid, lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "coverage.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
