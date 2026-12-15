#!/usr/bin/env python3
"""The measured timeline of one hardware evaluation, for the deck slide `eval-timeline` and the hardware learning page.

    .venv312/bin/python presentations/deck/figures/eval_timeline.py [timing/data/<run>]

Reads a recorded run of timing/timing_test.py (default: the run with the fast safety check, board E, 2026-12-14):
the PC stages from ``pc.json`` and the board stages of single evaluations from ``evaluations.json``. Draws two rows of
stacked bars on one time axis in milliseconds: digital (4,096 cycles at 1 MHz) and analog (0.1 s lead + 5 x 200 ms
windows); each bar is compile + write, the safety check as runs use it (the firmware interlock S3 and the safety mask
on every circuit, the full S4 decode on 1 circuit in 100, shown amortised), USB transfer, FPGA programming,
measure + reply, result to the PC. Writes ``eval_timeline.png`` here and a copy to docs/learn/figures/."""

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
SAMPLE = 100  # the backends' default: 1 circuit in 100 inside the mask still gets the full check
STAGES = [
    ("compile + write", "#9CC1EE"),
    ("safety check", "#2A78D6"),
    ("USB transfer", "#F2B48F"),
    ("FPGA programming", "#EB6834"),
    ("measure + reply", "#1B9E77"),
    ("result to PC", "#8C97AA"),
]
DARK = ("#2A78D6", "#1B9E77", "#EB6834")


def med(xs):
    """The median of a list (the figure shows medians)."""
    return statistics.median(xs)


def main() -> int:
    """Draw the figure from a recorded timing run."""
    run = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "timing", "data", "2026-12-14_board_E_fast")
    pc = json.load(open(os.path.join(run, "pc.json")))["genomes"]
    ev = json.load(open(os.path.join(run, "evaluations.json")))
    comp = med([g["compile_s"] + g["write_bin_s"] for g in pc]) * 1000
    if "mask_s" in pc[0]:  # the fast check: S3 + mask on every circuit, the full S4 on 1 in SAMPLE (amortised)
        s3, mask, s4 = (med([g[k] for g in pc]) for k in ("s3_s", "mask_s", "s4_s"))
        safe = (s3 + mask + s4 / SAMPLE) * 1000
    else:
        safe = med([g["verify_s"] for g in pc]) * 1000
    rows = [("digital\n4,096 cycles", "digital 4096 cycles"), ("analog\n1.1 s windows", "analog 1.1 s")]
    fig, ax = plt.subplots(figsize=(12, 3.6), dpi=150)
    totals = []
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
        x, y = 0.0, len(rows) - 1 - yi
        for (name, color), d in zip(STAGES, durs):
            ax.barh(y, d, left=x, color=color, edgecolor="white", height=0.62, label=name if yi == 0 else None)
            if d > 95:
                txt_color = "white" if color in DARK else "#14213D"
                ax.text(x + d / 2, y, f"{d:,.0f}", ha="center", va="center", fontsize=11, color=txt_color)
            x += d
        totals.append(x)
        ax.text(x + 15, y, f"{x / 1000:.2f} s", va="center", fontsize=13, fontweight="bold", color="#14213D")
    ax.set_yticks(range(len(rows)), [r[0] for r in reversed(rows)], fontsize=12)
    ax.set_xlim(0, max(totals) * 1.13)
    ax.set_xlabel(
        "milliseconds, one circuit (medians, board E; safety check: mask on every circuit, full decode on 1 in 100, "
        "amortised)",
        fontsize=10,
    )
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
