"""Concept diagram for the deck slide "encodings-direct-indirect": direct versus indirect genome encodings.

Left, direct (what bgm does today): the genome is a long string with one gene per node; every node of the 8x8
fabric is set by its own gene, so the picture of node settings is as irregular as the genome. Right, indirect: a short
description (a tile, a rule, a small network) is expanded by a generator into the settings of all 64 nodes, so the
fabric shows structure (here: one 2x2 tile repeated, with a slow change across the grid). Purely illustrative: the
colours stand for "kinds of node setting", no data is plotted. The genome size quoted for the direct case (64 nodes x
11 bits + an 8-bit output-pin gene = 712 bits) is mode twoin, preset fabric8, as computed by bgm.

Run: .venv312/bin/python presentations/deck/figures/encodings_direct_indirect.py  (writes the PNG next to this file)
"""

import os
import random

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, BODY, MUTED = "#14213D", "#3E4A5C", "#5F6878"
KINDS = ["#2A78D6", "#A9C6EE", "#EB6834", "#F5BFA6"]  # four kinds of node setting (illustrative)
BG = "#FCFCFB"


def grid(ax, x0, y0, size, colours):
    """Draw an 8x8 fabric of rounded node squares at (x0, y0) with side ``size``; colours[v][u] per node."""
    n = 8
    step = size / n
    for v in range(n):
        for u in range(n):
            ax.add_patch(FancyBboxPatch((x0 + u * step + 0.06 * step, y0 + (n - 1 - v) * step + 0.06 * step),
                                        0.88 * step, 0.88 * step, boxstyle="round,pad=0,rounding_size=0.04",
                                        fc=colours[v][u], ec="none"))  # fmt: skip


def strip(ax, x0, y0, w, h, colours):
    """A genome drawn as a strip of coloured genes."""
    k = len(colours)
    for i, c in enumerate(colours):
        ax.add_patch(Rectangle((x0 + i * w / k, y0), w / k * 0.9, h, fc=c, ec="none"))


def arrow(ax, a, b):
    """A plain ink arrow from point a to point b."""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=22, lw=2.2, color=INK))


def main():
    """Draw both halves and save encodings_direct_indirect.png (150 dpi)."""
    rng = random.Random(7)
    fig = plt.figure(figsize=(12.8, 4.0), dpi=150, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 4.0)
    ax.axis("off")

    # ---- left: direct
    ax.text(0.25, 3.68, "Direct (today)", fontsize=19, fontweight="bold", color=INK, va="center")
    genes = [rng.choice(KINDS) for _ in range(64)]
    strip(ax, 0.25, 2.55, 2.6, 0.42, genes[:24])
    ax.text(0.25, 2.3, "genome: one gene per node", fontsize=14, color=BODY, va="center")
    ax.text(0.25, 1.95, "64 nodes × 11 bits + 8 = 712 bits", fontsize=14, color=MUTED, va="center")
    arrow(ax, (3.0, 2.76), (3.6, 2.76))
    grid(ax, 3.7, 0.55, 2.4, [genes[v * 8 : v * 8 + 8] for v in range(8)])
    ax.text(4.9, 0.28, "each node set by its own gene", fontsize=14, color=BODY, ha="center", va="center")

    ax.plot([6.4, 6.4], [0.3, 3.75], color="#D8D4C8", lw=1.5)

    # ---- right: indirect
    ax.text(6.65, 3.68, "Indirect", fontsize=19, fontweight="bold", color=INK, va="center")
    tile = [[KINDS[0], KINDS[2]], [KINDS[1], KINDS[0]]]
    strip(ax, 6.65, 2.55, 0.75, 0.42, [tile[0][0], tile[0][1], tile[1][0], tile[1][1], KINDS[3]])
    ax.text(6.65, 2.1, "short\ndescription", fontsize=14, color=BODY, va="center", linespacing=1.3)
    arrow(ax, (7.55, 2.76), (8.05, 2.76))
    ax.add_patch(FancyBboxPatch((8.15, 2.42), 1.34, 0.68, boxstyle="round,pad=0,rounding_size=0.1",
                                fc="#ECE8DD", ec="none"))  # fmt: skip
    ax.text(8.82, 2.76, "generator", fontsize=15, fontweight="bold", color=INK, ha="center", va="center")
    ax.text(8.82, 1.95, "tiling · CPPN ·\ncellular automaton", fontsize=13, color=MUTED, ha="center", va="center",
            linespacing=1.3)  # fmt: skip
    arrow(ax, (9.6, 2.76), (10.0, 2.76))
    cols = []
    for v in range(8):
        row = []
        for u in range(8):
            c = tile[v % 2][u % 2]
            if u + v >= 11 and c == KINDS[1]:  # a slow change across the grid
                c = KINDS[3]
            row.append(c)
        cols.append(row)
    grid(ax, 10.1, 0.55, 2.4, cols)
    ax.text(11.3, 0.28, "structure repeats", fontsize=14, color=BODY, ha="center", va="center")

    out = os.path.join(HERE, "encodings_direct_indirect.png")
    fig.savefig(out, dpi=150, facecolor=BG)
    print("wrote", out)


if __name__ == "__main__":
    main()
