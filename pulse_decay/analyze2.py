#!/usr/bin/env python3
"""Analyse the Phase 1 pulse-ring trials: summary tables and the figure (no board needed).

    .venv312/bin/python pulse_decay/analyze2.py <results folder>

Why (WORKLOG item 23): turns ``runs/pulse_decay/ph1`` (board I: calibration, control, sweep, zoom, long observation,
aggressors) and ``runs/pulse_decay/ph1_<board>`` (boards A–G: calibration, control, a short sweep) into the report's
numbers. Per mix (0–63: which of the six detours are switched in) and polarity: the lap time (lap mode), the fate of
the pulse (``died`` / ``saturated`` = grew until the ring was full / ``running`` = still circulating at the last
reading) and the laps until it ended. From the width counters of running pulses: the share of laps in which the pulse
was wider than each comparator delay (0 or 1 = clearly narrower / wider, in between = sitting at that width; above
1 = the complementary part of the lap is narrower than that delay). Writes ``summary.md``, ``phase1.png`` and copies
nothing: the raw trials stay in ``runs/`` (board I's are copied by hand into the results folder)."""

from __future__ import annotations

import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARDS = "ABCDEFGI"
COL = {"died": "#2A78D6", "saturated": "#EB6834", "running": "#1B9E77", "none": "#9AA3B2"}


def load(board: str) -> list[dict]:
    """All trials of one board."""
    d = os.path.join(ROOT, "runs", "pulse_decay", "ph1" if board == "I" else f"ph1_{board}")
    return [json.loads(x) for x in open(os.path.join(d, "trials.jsonl"))]


def lap_times(R: list[dict]) -> dict:
    """{mix: lap time in ns} from the lap-mode trials (period = two laps)."""
    out = {}
    for m in range(64):
        f = [(r["counts"][-1] - r["counts"][0]) / (r["t_us"][-1] - r["t_us"][0]) for r in R
             if r["stage"] == "lap" and r["mix"] == m and r["counts"][-1] > r["counts"][0]]  # fmt: skip
        out[m] = 500 / statistics.mean(f)
    return out


def cell(rs: list[dict]) -> tuple[str, float, dict]:
    """(most common fate, median laps, fate counts) of a group of trials."""
    fates = {f: sum(r["fate"] == f for r in rs) for f in COL}
    return max(fates, key=fates.get), statistics.median(r["laps"] for r in rs), {k: v for k, v in fates.items() if v}


def main() -> int:
    """Write summary.md and phase1.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    data = {b: load(b) for b in BOARDS}
    R = data["I"]
    lap = lap_times(R)
    order = sorted(range(64), key=lambda m: lap[m])
    S = [r for r in R if r["stage"] == "sweep"]
    L = ["# Pulse decay, Phase 1: summary", "",
         f"Board I: {len(S):,} sweep trials (64 mixes × 2 polarities × 3 widths × 30), "
         f"{sum(r['stage'] == 'zoom' for r in R):,} zoom and long-observation trials, "
         f"{sum(r['stage'] == 'agg' for r in R):,} aggressor trials, "
         f"{sum(r['stage'] == 'control' for r in R)} control trials (all at 0). Boards A–G: 1,920 sweep trials "
         "each.", "",
         "## Board I: fate and laps per mix (pulse width step 3, 30 trials; mixes ordered by lap time)", "",
         "| Mix (detours in) | Lap time | High pulse | Low pulse |", "|---|---|---|---|"]  # fmt: skip
    for m in order:
        row = []
        for p in (0, 1):
            f, laps, _ = cell([r for r in S if r["mix"] == m and r["pol"] == p and r["wsel"] == 3])
            row.append("still running after 195 µs" if f == "running" else f"{f}, {laps:.0f} laps")
        L.append(f"| {m} ({m:06b}) | {lap[m]:.1f} ns | {row[0]} | {row[1]} |")
    Z = [r for r in R if r["stage"] == "zoom"]
    L += ["", "## Board I: near the balance point, longer observation", "",
          "| Mix | Pulse | Observed for | Trials | Fates | Laps: shortest / median / longest |",
          "|---|---|---|---|---|---|"]  # fmt: skip
    for long_ in (False, True):
        zs = [r for r in Z if (r["t_us"][-1] > 60000) == long_]
        for m in sorted({r["mix"] for r in zs}):
            for p in (0, 1):
                rs = [r for r in zs if r["mix"] == m and r["pol"] == p]
                _, _, fates = cell(rs)
                laps = sorted(r["laps"] for r in rs)
                L.append(f"| {m} | {'low' if p else 'high'} | {rs[0]['t_us'][-1] / 1000:.0f} ms | {len(rs)} | "
                         + ", ".join(f"{k} {v}" for k, v in fates.items())
                         + f" | {laps[0]:,} / {laps[len(laps) // 2]:,} / {laps[-1]:,} |")  # fmt: skip
    A = [r for r in R if r["stage"] == "agg"]
    L += ["", "## Board I: neighbouring activity (aggressor oscillators), 40 interleaved trials per condition", "",
          "| Mix | Pulse | Off | Near bank | Far bank | Both | Change with both |",
          "|---|---|---|---|---|---|---|"]  # fmt: skip
    for m in sorted({r["mix"] for r in A}):
        for p in (0, 1):
            med = [statistics.mean(r["laps"] for r in A if (r["mix"], r["pol"], r["aggn"], r["aggf"]) == (m, p, n, f))
                   for n, f in ((0, 0), (1, 0), (0, 1), (1, 1))]  # fmt: skip
            L.append(f"| {m} | {'low' if p else 'high'} | " + " | ".join(f"{x:,.1f}" for x in med)
                     + f" | {100 * (med[3] / med[0] - 1):+.2f} % |")  # fmt: skip
    L += ["", "(Laps are means; for pulses still running at the reading they measure the lap RATE over 195 µs.)", "",
          "## All boards: where the balance lies (high pulse, width step 3)", "",
          "| Board | Lap time, mix 0 / mix 63 | Mixes with persisting pulses | Mixes where the high pulse grows |",
          "|---|---|---|---|"]  # fmt: skip
    fate_map = {}
    for b in BOARDS:
        Rb = data[b]
        lb = lap_times(Rb)
        Sb = [r for r in Rb if r["stage"] == "sweep" and r["pol"] == 0 and r["wsel"] == 3]
        fate_map[b] = {m: cell([r for r in Sb if r["mix"] == m])[0] for m in range(64)}
        run = [m for m in range(64) if fate_map[b][m] == "running"]
        grow = [m for m in range(64) if fate_map[b][m] == "saturated"]
        L.append(f"| {b} | {lb[0]:.1f} / {lb[63]:.1f} ns | {len(run)}: {', '.join(map(str, run)) or '—'} | "
                 f"{len(grow)}{': ' + ', '.join(map(str, grow)) if 0 < len(grow) <= 14 else ''} |")  # fmt: skip
    open(os.path.join(out, "summary.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:6]))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.4), dpi=150, gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axes[0]
    top = 2e4
    for p, mk in ((0, "o"), (1, "s")):
        for m in order:
            f, laps, _ = cell([r for r in S if r["mix"] == m and r["pol"] == p and r["wsel"] == 3])
            y = top if f == "running" else max(laps, 0.7)
            ax.scatter([lap[m]], [y], marker=mk, s=34, color=COL[f], facecolors=COL[f] if p == 0 else "white", zorder=3)
    ax.axhline(top, color="#5F6878", lw=0.8, ls="--")
    note = "still running at the last reading (≥ 5,000 laps; up to 3.2 million in 127 ms)"
    ax.text(15.5, top * 1.25, note, fontsize=8.5, color="#5F6878")
    ax.set_yscale("log")
    ax.set_ylim(0.6, top * 3)
    ax.set_xlabel("lap time of the mix (ns): more and longer detours →")
    ax.set_ylabel("laps until the pulse ended (median of 30)")
    ax.set_title("Board I: lifetime against the mix of compact and long-wire stages", loc="left", fontsize=10.5)
    ax.legend(handles=[Line2D([], [], marker="o", ls="none", color="#14213D", label="high pulse"),
                       Line2D([], [], marker="s", ls="none", color="#14213D", mfc="white", label="low pulse"),
                       Patch(color=COL["died"], label="died"), Patch(color=COL["saturated"], label="grew until full"),
                       Patch(color=COL["running"], label="still running")],
              frameon=False, fontsize=8.5, loc="center left")  # fmt: skip
    ax = axes[1]
    for i, b in enumerate(BOARDS):
        for j, m in enumerate(order):
            ax.add_patch(plt.Rectangle((j, len(BOARDS) - 1 - i), 0.94, 0.86, color=COL[fate_map[b][m]], lw=0))
    ax.set_xlim(0, 64)
    ax.set_ylim(0, len(BOARDS))
    ax.set_yticks([len(BOARDS) - 1 - i + 0.43 for i in range(len(BOARDS))], [f"board {b}" for b in BOARDS])
    ax.set_xticks([0.5, 16.5, 32.5, 48.5, 63.5], ["shortest lap", "", "", "", "longest lap"])
    ax.set_xlabel("the 64 mixes, ordered by board I's lap time")
    ax.set_title("Every board: fate of a high pulse in each mix (same bitstream)", loc="left", fontsize=10.5)
    for a in axes:
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "phase1.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
