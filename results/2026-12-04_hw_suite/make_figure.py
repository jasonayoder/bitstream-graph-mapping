"""Figure for this result: held-out balanced accuracy of every task-suite setting evolved on hardware (2026-12-04),
from the summary.json of each subfolder, with the chance level (0.5) and the "solved" threshold (0.95) marked.
Run: python results/2026-12-04_hw_suite/make_figure.py"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = {
    "seq10": "seq-detect 10 (falling edge)",
    "deb2": "debounce m = 2",
    "seq101": "seq-detect 101",
    "seq1101": "seq-detect 1101",
    "seq11010": "seq-detect 11010",
    "deb3": "debounce m = 3",
    "tone8": "tone discrimination T = 8",
    "count3": "pulse counter k = 3",
    "count1": "pulse counter k = 1",
    "count2": "pulse counter k = 2",
    "delay8": "delay line d = 8",
}
BLUE, TEXT, MUTED, GRID = "#2a78d6", "#111111", "#555555", "#e6e6e6"


def main():
    """Read every setting's held-out score and draw one horizontal bar per setting, best first."""
    rows = []
    for key, label in LABELS.items():
        s = json.load(open(os.path.join(HERE, key, "summary.json")))
        rows.append((label, s["heldout"], s["evaluations"]))
    rows.sort(key=lambda r: r[1])
    fig, ax = plt.subplots(figsize=(7.6, 4.6), dpi=150)
    ys = range(len(rows))
    ax.barh(ys, [r[1] - 0.4 for r in rows], left=0.4, height=0.62, color=BLUE, zorder=2)
    for y, (_label, h, n) in zip(ys, rows):
        ax.text(h + 0.006, y, f"{h:.3f}  ({n:,} eval.)", va="center", fontsize=8.5, color=MUTED)
    ax.set_yticks(list(ys), [r[0] for r in rows], fontsize=9, color=TEXT)
    for x, txt in ((0.5, "chance"), (0.95, "solved")):
        ax.axvline(x, color="#888888", linewidth=1, linestyle=(0, (3, 3)), zorder=3)
        ax.text(x, len(rows) - 0.35, txt, ha="center", va="bottom", fontsize=8.5, color=MUTED)
    ax.set_xlim(0.4, 1.08)
    ax.set_ylim(-0.6, len(rows) + 0.2)
    ax.set_xlabel("held-out balanced accuracy", fontsize=9.5, color=MUTED)
    ax.set_title("Digital task suite on hardware: best genome per setting", fontsize=11, loc="left", color=TEXT)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "suite_heldout.png"))
    print("wrote suite_heldout.png")


if __name__ == "__main__":
    main()
