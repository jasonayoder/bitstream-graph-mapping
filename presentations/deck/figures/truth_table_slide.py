"""A node's function is its LUT's 16 truth-table bits: the figure for the deck's slide "A truth table is 16 bits".

    .venv312/bin/python presentations/deck/figures/truth_table_slide.py   # writes truth_table_slide.png here

What it draws: left, the 16-entry truth table of a 4-input look-up table (LUT): entry k is the output when the inputs
(in3 in2 in1 in0) spell k in binary, shown for the example function in0 AND in1 (= 0x8888, entries 3, 7, 11, 15 are 1).
Right, where those 16 bits are stored in the tile: the two rows of logic cell 0 (B0, B1), columns 36-43, each cell
labelled with the entry k it holds — positions from bgm's own table (``bgm.chip.tables.lut_pos``, the IceStorm order
LUT_PERM; journal 01). For logic cell j the same columns are used two rows lower per cell (rows 2j, 2j+1).

Why it matters: changing a node's function only rewrites these 16 bits; nothing else in the chip moves. Palette:
deck.css.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, BLUE, SURF, GRID = "#14213D", "#5F6878", "#2A78D6", "#F1EFE9", "#D3CFC4"
FUNC = 0x8888  # in0 AND in1


def main():
    """Draw the truth table and its storage positions; save truth_table_slide.png next to this script."""
    from bgm.chip.tables import lut_pos

    fig, ax = plt.subplots(figsize=(14.5, 4.6), dpi=150)
    x0 = 3.0
    # left: the truth table
    ax.text(x0 - 0.3, 0.5, "entry k", ha="right", va="center", fontsize=14, color=INK, fontweight="bold")
    for k in range(16):
        ax.text(x0 + k + 0.5, 0.5, str(k), ha="center", va="center", fontsize=14, color=INK, fontweight="bold")
        for i, name in enumerate(("in3", "in2", "in1", "in0")):
            bit = (k >> (3 - i)) & 1
            ax.text(x0 + k + 0.5, 1.5 + i, str(bit), ha="center", va="center", fontsize=13,
                    color=INK if bit else MUTED)
        on = (FUNC >> k) & 1
        ax.add_patch(Rectangle((x0 + k + 0.06, 5.56), 0.88, 0.88, fc=BLUE if on else SURF, ec="none"))
        ax.text(x0 + k + 0.5, 6.0, str(on), ha="center", va="center", fontsize=14, fontweight="bold",
                color="white" if on else MUTED)
    for i, name in enumerate(("in3", "in2", "in1", "in0")):
        ax.text(x0 - 0.3, 1.5 + i, name, ha="right", va="center", fontsize=13, color=INK)
    ax.text(x0 - 0.3, 6.0, "output", ha="right", va="center", fontsize=14, color=INK, fontweight="bold")
    ax.plot([x0, x0 + 16], [1.0, 1.0], color=GRID, lw=1.2)
    ax.plot([x0, x0 + 16], [5.45, 5.45], color=GRID, lw=1.2)
    ax.text(x0 + 8, 7.3, "example: in0 AND in1 → 16 bits = 0x8888", ha="center", va="center", fontsize=14,
            color=BLUE, fontweight="bold")
    # right: where the bits sit in logic cell 0's two rows
    rx = 23.5
    cell = 1.15
    for k in range(16):
        r, c = lut_pos(0, k)
        x = rx + (c - 36) * cell
        y = 2.2 + r * cell
        on = (FUNC >> k) & 1
        ax.add_patch(Rectangle((x + 0.05, y + 0.05), cell - 0.1, cell - 0.1, fc=BLUE if on else SURF, ec="none"))
        ax.text(x + cell / 2, y + cell / 2, str(k), ha="center", va="center", fontsize=14, fontweight="bold",
                color="white" if on else INK)
    for r in (0, 1):
        ax.text(rx - 0.3, 2.2 + r * cell + cell / 2, f"B{r}", ha="right", va="center", fontsize=13, color=MUTED)
    for c in range(36, 44):
        ax.text(rx + (c - 36) * cell + cell / 2, 2.0, str(c), ha="center", va="bottom", fontsize=12, color=MUTED)
    ax.text(rx + 4 * cell, 1.0, "stored in logic cell 0, columns 36–43", ha="center", va="center", fontsize=14,
            color=INK, fontweight="bold")
    ax.text(rx + 4 * cell, 5.25, "the order is scrambled:\nentry 0 sits in row B0, column 40", ha="center",
            va="top", fontsize=13, color=MUTED)
    ax.add_patch(FancyArrowPatch((x0 + 16.4, 6.0), (rx - 1.4, 3.4), arrowstyle="-|>", mutation_scale=22,
                                 color=INK, lw=1.6, connectionstyle="arc3,rad=0.25"))
    ax.set_xlim(-0.2, rx + 8 * cell + 0.4)
    ax.set_ylim(7.9, 0.0)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    out = os.path.join(HERE, "truth_table_slide.png")
    fig.savefig(out, facecolor="#FCFCFB", bbox_inches="tight", pad_inches=0.12)
    print("wrote", out)


if __name__ == "__main__":
    main()
