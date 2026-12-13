"""How the clock reaches the flip-flops of every tile, and where the column buffers sit (deck slide `clock-colbuf`).

    python presentations/deck/figures/clock_path.py     # writes clock_path.png next to this script

Left: the iCE40UP5K floorplan (logic tiles, the two RAM columns at x = 6 and 19, IO rows) with the logic tiles that
hold a column-buffer enable (rows 4/5, 14/15, 26/27: 22 logic columns × 6 rows = 132 tiles) and the clock pin 35 in
IO tile (12, 31). Right: the clock path as five stages with the configuration bits of each. Source: journal 01
(iCE40 bitstream and tiles, "Global clock and column buffers"); the 8×8 standard fabric from bgm's ``twoin`` preset
``fabric8`` (tiles x 10-17, y 23-30). Palette from ``deck/project/deck.css``.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, BODY, MUTED, SURF = "#14213D", "#3E4A5C", "#5F6878", "#FCFCFB"
BLUE, ORANGE, ORANGE_TEXT, GREEN = "#2A78D6", "#EB6834", "#B84A17", "#1B7F5B"
LOGIC, RAM, IO = "#BFD5F0", "#F6C9B0", "#BFE0CE"
LOGIC_X = [x for x in range(1, 25) if x not in (6, 19)]
COLBUF_ROWS = (4, 5, 14, 15, 26, 27)
STAGES = [  # title, subtitle, bits, colour
    ("Pin 35", "clock input", "IO tile (12, 31)", "#C9CFD8"),
    ("Global net 4", "to all columns", "IO tile config", "#C9CFD8"),
    ("Column buffer", "one per segment", "ColBufCtrl B13[7]", ORANGE),
    ("Tile clock select", "picks net 4", "B2[0–2] B3[0,2]", "#C9CFD8"),
    ("Flip-flops", "8 per tile", "B(2j)[45]", "#C9CFD8"),
]


def floorplan(ax):
    """The chip's tiles, the column-buffer tiles (black squares), pin 35 and the 8×8 fabric outline."""
    ax.set_xlim(-0.8, 25.8)
    ax.set_ylim(-3.6, 33.9)
    ax.set_aspect("equal")
    ax.axis("off")
    for x in range(1, 25):
        for y in range(0, 32):
            fc = IO if y in (0, 31) else (RAM if x in (6, 19) else LOGIC)
            ax.add_patch(Rectangle((x - 0.44, y - 0.44), 0.88, 0.88, fc=fc, ec="none"))
    for x in LOGIC_X:
        for y in COLBUF_ROWS:
            ax.add_patch(Rectangle((x - 0.25, y - 0.25), 0.5, 0.5, fc=INK, ec="none", zorder=3))
    ax.add_patch(Rectangle((12 - 0.5, 31 - 0.5), 1.0, 1.0, fc="none", ec=ORANGE, lw=2.2, zorder=4))
    ax.text(12, 32.9, "pin 35", ha="center", va="center", fontsize=10, color=ORANGE_TEXT, fontweight="bold")
    ax.add_patch(Rectangle((9.5, 22.5), 8, 8, fc="none", ec=INK, lw=1.6, ls=(0, (3, 2)), zorder=4))
    ax.text(12.5, -2.1, "■ column-buffer enable (132 tiles)", ha="center", va="center", fontsize=10, color=BODY)
    ax.text(13.5, 21.6, "8×8 fabric", ha="center", va="top", fontsize=10, color=INK, fontweight="bold",
            bbox=dict(fc=SURF, ec="none", pad=1.0), zorder=5)


def chain(ax):
    """The five clock stages left to right, with the configuration bits under each."""
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 30)
    ax.axis("off")
    w, gap = 18.0, 2.1
    for i, (t, sub, bits, col) in enumerate(STAGES):
        x0 = i * (w + gap) + 0.5
        warm = col == ORANGE
        ax.add_patch(FancyBboxPatch((x0, 13.5), w, 9.5, boxstyle="round,pad=0,rounding_size=0.8",
                                    fc="#FBE3D6" if warm else "#ECE8DD", ec=ORANGE if warm else "none",
                                    lw=2.5))  # fmt: skip
        ax.text(x0 + w / 2, 19.6, t, ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK)
        ax.text(x0 + w / 2, 16.2, sub, ha="center", va="center", fontsize=10.5, color=BODY)
        ax.text(x0 + w / 2, 10.4, bits, ha="center", va="center", fontsize=10, color=INK, family="monospace")
        if i < len(STAGES) - 1:
            ax.add_patch(FancyArrowPatch((x0 + w + 0.3, 18.25), (x0 + w + gap - 0.3, 18.25), arrowstyle="-|>",
                                         mutation_scale=16, color=MUTED, lw=1.8))  # fmt: skip
    x2 = 2 * (w + gap) + 0.5 + w / 2
    ax.text(x2, 5.6, "0 = off: the column segment\ngets no clock at all", ha="center", va="center", fontsize=10.5,
            color=ORANGE_TEXT, linespacing=1.25)  # fmt: skip
    ax.text(50, 27.4, "The clock path, and the bits that configure each stage", ha="center", va="center",
            fontsize=12, color=BODY)  # fmt: skip


def main():
    """Floorplan on the left, clock chain on the right; saves clock_path.png."""
    fig = plt.figure(figsize=(1664 / 150, 520 / 150), dpi=150)
    floorplan(fig.add_axes([0.0, 0.0, 0.25, 1.0]))
    chain(fig.add_axes([0.27, 0.05, 0.72, 0.9]))
    out = os.path.join(HERE, "clock_path.png")
    fig.savefig(out, facecolor=SURF)
    print("wrote", out)


if __name__ == "__main__":
    main()
