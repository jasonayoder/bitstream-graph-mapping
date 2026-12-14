#!/usr/bin/env python3
"""The measured timeline of one hardware evaluation, for the deck slide `eval-timeline` and the hardware learning page.

    .venv312/bin/python presentations/deck/figures/eval_timeline.py [timing/data/<run>]

Reads a recorded run of timing/timing_test.py (default: the first run, board E, 2026-12-14): the PC stages from
``pc.json`` and the board stages of single evaluations from ``evaluations.json``. Draws two rows of stacked bars on one
time axis in milliseconds: digital (4,096 cycles at 1 MHz) and analog (0.1 s lead + 5 x 200 ms windows); each bar is
compile + write, safety check, USB transfer, FPGA programming, measure + reply, result to the PC. Writes
``eval_timeline.png`` here and a copy to docs/learn/figures/."""

from __future__ import annotations

import json
import os
import shutil
import statistics
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
STAGES = [
    ("compile + write", "#9CC1EE"),
    ("safety check (PC)", "#2A78D6"),
    ("USB transfer", "#F2B48F"),
    ("FPGA programming", "#EB6834"),
    ("measure + reply", "#1B9E77"),
    ("result to PC", "#8C97AA"),
]


def main() -> int:
    """Draw the figure from a recorded timing run."""
    run = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "timing", "data", "2026-12-14_board_E")
    pc = json.load(open(os.path.join(run, "pc.json")))["genomes"]
    ev = json.load(open(os.path.join(run, "evaluations.json")))

    def med(xs):
        """The median of a list (the figure shows medians)."""
        return statistics.median(xs)

    comp = med([g["compile_s"] + g["write_bin_s"] for g in pc]) * 1000
    safe = med([g["verify_s"] for g in pc]) * 1000
    rows = [("digital\n4,096 cycles", "digital 4096 cycles"), ("analog\n1.1 s windows", "analog 1.1 s")]
    fig, ax = plt.subplots(figsize=(12, 3.6), dpi=150)
    for yi, (_label, case) in enumerate(rows):
        r = [e for e in ev if e["case"] == case and e["batch"] == 1]
        durs = [
            comp,
            safe,
            med([e["usb_write_s"] for e in r]) * 1000,
            med([e["rp_program_s"] for e in r]) * 1000,
            med([e["program_to_result_s"] for e in r]) * 1000,
            med([e["result_to_pc_s"] for e in r]) * 1000,
        ]
        x = 0.0
        y = len(rows) - 1 - yi
        for (name, color), d in zip(STAGES, durs):
            ax.barh(y, d, left=x, color=color, edgecolor="white", height=0.62, label=name if yi == 0 else None)
            if d > 400:
                ax.text(
                    x + d / 2,
                    y,
                    f"{d:,.0f} ms",
                    ha="center",
                    va="center",
                    fontsize=11,
                    color="white" if color in ("#2A78D6", "#1B9E77", "#EB6834") else "#14213D",
                )
            x += d
        ax.text(x + 40, y, f"{x / 1000:.1f} s", va="center", fontsize=13, fontweight="bold", color="#14213D")
    ax.set_yticks(range(len(rows)), [r[0] for r in reversed(rows)], fontsize=12)
    ax.set_xlim(0, 4900)
    ax.set_xlabel("milliseconds, one circuit sent alone (medians, board E)", fontsize=11)
    ax.legend(ncol=6, fontsize=10, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.3))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="x", labelsize=10)
    fig.tight_layout()
    out = os.path.join(HERE, "eval_timeline.png")
    fig.savefig(out)
    shutil.copy(out, os.path.join(ROOT, "docs", "learn", "figures", "eval_timeline.png"))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
