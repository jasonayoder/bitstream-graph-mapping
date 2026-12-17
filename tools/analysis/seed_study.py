#!/usr/bin/env python3
"""Seed-pool study of the slow-oscillator map: every arm against the pure random baseline (no boards needed).

    .venv312/bin/python tools/analysis/seed_study.py <out folder>

Why (WORKLOG item 19): the user asked whether starting MAP-Elites from "a bunch of random loops and mutations of
them" fills the slow-oscillator map better than purely random circuits. Seven arms ran overnight (2026-12-17), each
1 hour on all nine boards from a seed pool (``configs/seed_pools/``, ``tools/studies/seed_pools.py``), otherwise
identical to the random baseline of 2026-12-16. This reads every evaluation of every arm and writes:

- ``coverage.png``: left, occupied share of the 448 cells against circuits generated, mean over the nine boards per
  arm (the baseline in black); right, final coverage of every board per arm (one dot per board);
- ``report.md``: per arm the final coverage (mean, range, per board, boards beating the baseline on the same board),
  coverage right after the pool versus at the end, map rows (loop-tangle bins) reached, cells holding a steady
  circuit (window-to-window spread below 3 %, the objective's steadiness 0.5 or more), and the slowest steady
  circuits; ``slow_steady.csv``: every steady circuit below 300 kHz (arm, board, evaluation, frequency, spread).

Every circuit was measured once (5 × 200 ms windows, no re-measurement, as in the baseline): a single steady-looking
measurement of a slow circuit is a candidate, not a confirmed steady oscillator."""

from __future__ import annotations

import csv
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from slow_osc_features import board_letters  # noqa: E402

ARMS = (  # (label, run-folder prefix, pool size)
    ("random (baseline)", "2026-12-16_hw-slow-osc-random", 0),
    ("loops", "2026-12-17_hw-slow-osc-seed-loops", 200),
    ("loops_bg", "2026-12-17_hw-slow-osc-seed-loops-bg", 200),
    ("coupled", "2026-12-17_hw-slow-osc-seed-coupled", 200),
    ("biased", "2026-12-17_hw-slow-osc-seed-biased", 200),
    ("elites", "2026-12-17_hw-slow-osc-seed-elites", 105),
    ("rings", "2026-12-17_hw-slow-osc-seed-rings", 200),
    ("slow", "2026-12-17_hw-slow-osc-seed-slow", 200),
)
CELLS = 56 * 8
STEADY = 0.03  # spread below 3 % = steadiness >= 0.5


def runs_of(prefix):
    """The run folders of one arm: exactly <prefix>-<6-character board serial suffix>."""
    out = []
    for d in sorted(glob.glob(os.path.join(ROOT, "runs", prefix + "-*"))):
        tail = os.path.basename(d)[len(prefix) + 1 :]
        if len(tail) == 6 and "-" not in tail:
            out.append(d)
    return out


def read_run(d):
    """Per evaluation in order: (cell or None, frequency, spread). Cell = (frequency bin, tangle bin) of a circuit
    that would enter the archive (objective > 0)."""
    rows = []
    for line in open(os.path.join(d, "evaluations.jsonl")):
        e = json.loads(line)
        m = e.get("metrics") or {}
        cell = (min(int(e["measures"][0]), 55), min(int(e["measures"][1]), 7)) if e["fitness"] > 0 else None
        rows.append((cell, m.get("f_mean_hz") or 0.0, m.get("spread", float("inf"))))
    return rows


def main() -> int:
    """Read all arms, write the figure, the report and the table of slow steady circuits."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    letters = board_letters()
    data = {}  # label -> {board: rows}
    for label, prefix, _ in ARMS:
        data[label] = {letters[d[-6:]]: read_run(d) for d in runs_of(prefix)}
    boards = sorted(data[ARMS[0][0]])
    base = data[ARMS[0][0]]

    def coverage(rows, upto=None):
        return 100 * len({c for c, _, _ in rows[:upto] if c}) / CELLS

    lines = ["# Seed-pool study: every arm against pure random sampling", "",
             "Nine boards per arm, 1 hour each (~2,950 circuits per board). Coverage = share of the 448 cells "
             "holding a circuit (objective > 0). Steady = window-to-window spread below 3 %. Every circuit measured "
             "once.", "",
             "## Coverage", "",
             "| Arm | Mean | Range | Boards above the baseline (same board) | After the pool | Boards reaching "
             "< 1 MHz / < 100 kHz | Rows reached (tangle bins) |",
             "|---|---|---|---|---|---|---|"]  # fmt: skip
    per_board = {}
    slow_rows = []
    summary = {}
    for label, _, pool in ARMS:
        runs = data[label]
        cov = {b: coverage(r) for b, r in runs.items()}
        per_board[label] = cov
        after = statistics.mean(coverage(r, pool) for r in runs.values()) if pool else None
        better = sum(cov[b] > coverage(base[b]) for b in boards)
        rows_hit = sorted({c[1] for r in runs.values() for c, _, _ in r if c})
        # frequency bins: 0-19 = 1-10 kHz, 20 = 10 kHz, 30 = 100 kHz, 40 = 1 MHz (0.1 decade each above 10 kHz)
        mhz = sum(any(c and c[0] < 40 for c, _, _ in r) for r in runs.values())
        khz100 = sum(any(c and c[0] < 30 for c, _, _ in r) for r in runs.values())
        mean_c, lo, hi = statistics.mean(cov.values()), min(cov.values()), max(cov.values())
        lines.append(f"| {label} | {mean_c:.1f} % | {lo:.1f}–{hi:.1f} % | {'—' if not pool else f'{better} of 9'} | "
                     f"{'—' if after is None else f'{after:.1f} %'} | {mhz} / {khz100} | "
                     f"{', '.join(map(str, rows_hit))} |")  # fmt: skip
        steady_cells, slowest = [], []
        for b, r in runs.items():
            steady_cells.append(len({c for c, _, s in r if c and s < STEADY}))
            for i, (c, f, s) in enumerate(r):
                if c and s < STEADY and f < 3e5:
                    slow_rows.append({"arm": label, "board": b, "evaluation": i, "f_hz": round(f, 1),
                                      "spread_pct": round(100 * s, 2), "tangle_bin": c[1]})  # fmt: skip
            st = [f for c, f, s in r if c and s < STEADY]
            if st:
                slowest.append((min(st), b))
        summary[label] = (statistics.mean(steady_cells), min(slowest) if slowest else None,
                          sum(1 for x in slow_rows if x["arm"] == label and x["f_hz"] < 1e5))  # fmt: skip
    lines += ["", "Rows: 0 = no loop, 1 = 1 node, 2 = 2, 3 = 3–4, 4 = 5–8, 5 = 9–16, 6 = 17–32, 7 = 33–64 nodes.", "",
              "**Per board (% of the 448 cells):**", "", "| Arm | " + " | ".join(boards) + " |",
              "|---|" + "---|" * len(boards)]  # fmt: skip
    for label, _, _ in ARMS:
        lines.append(f"| {label} | " + " | ".join(f"{per_board[label][b]:.1f}" for b in boards) + " |")
    lines += ["", "## Steady circuits", "", "| Arm | Steady cells per board (mean) | Slowest steady circuit | "
              "Steady circuits below 100 kHz (all boards) |", "|---|---|---|---|"]  # fmt: skip
    for label, _, _ in ARMS:
        sc, sl, n100 = summary[label]
        slowest = "—" if not sl else f"{sl[0] / 1e3:,.1f} kHz (board {sl[1]})"
        lines.append(f"| {label} | {sc:.1f} | {slowest} | {n100} |")
    open(os.path.join(out, "report.md"), "w").write("\n".join(lines) + "\n")
    slow_rows.sort(key=lambda x: x["f_hz"])
    with open(os.path.join(out, "slow_steady.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["arm", "board", "evaluation", "f_hz", "spread_pct", "tangle_bin"])
        w.writeheader()
        w.writerows(slow_rows)
    print("\n".join(lines))

    # figure
    ink, grid = "#14213D", "#E4E1D8"
    colors = {"loops": "#2A78D6", "loops_bg": "#6FA8E8", "coupled": "#1B9E77", "biased": "#7570B3",
              "elites": "#EB6834", "rings": "#C9A227", "slow": "#B5446E"}  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150, gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    ends = []
    for label, _, _ in ARMS:
        runs = list(data[label].values())
        n = min(len(r) for r in runs)
        curves = []
        for r in runs:
            occ, ys = set(), []
            for c, _, _ in r[:n]:
                if c:
                    occ.add(c)
                ys.append(100 * len(occ) / CELLS)
            curves.append(ys)
        mean = [statistics.mean(v) for v in zip(*curves)]
        is_base = label.startswith("random")
        ax.plot(range(1, n + 1), mean, color=ink if is_base else colors[label], lw=2.4 if is_base else 1.6,
                ls="--" if is_base else "-", zorder=3)  # fmt: skip
        ends.append([mean[-1], n, label, ink if is_base else colors[label]])
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 0.9)
    for y, n, label, col in ends:
        ax.text(n * 1.01, y, f"{label}  {statistics.mean(per_board[label].values()):.1f} %", va="center", fontsize=9,
                color=col)  # fmt: skip
    ax.set_xlim(0, 3000 * 1.3)
    ax.set_xlabel("circuits generated (per board)", color=ink)
    ax.set_ylabel("occupied cells, mean of 9 boards (% of 448)", color=ink)
    ax.set_title("Coverage against circuits generated", loc="left", color=ink, fontsize=11)
    ax = axes[1]
    labels = [label for label, _, _ in ARMS]
    for i, label in enumerate(labels):
        vals = [per_board[label][b] for b in boards]
        col = ink if label.startswith("random") else colors[label]
        ax.scatter([i] * len(vals), vals, color=col, s=22, alpha=0.8, zorder=3)
        ax.plot([i - 0.3, i + 0.3], [statistics.median(vals)] * 2, color=col, lw=2)
    ax.set_xticks(range(len(labels)), [x.replace(" (baseline)", "") for x in labels], rotation=35, ha="right")
    ax.set_ylabel("final coverage per board (%)", color=ink)
    ax.set_title("Each board after 1 hour (bar = median)", loc="left", color=ink, fontsize=11)
    for a in axes:
        a.grid(axis="y", color=grid, lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "coverage.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
