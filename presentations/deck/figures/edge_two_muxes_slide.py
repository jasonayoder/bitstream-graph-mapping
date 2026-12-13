"""One graph edge, end to end, as two multiplexer settings: the figure for the deck's slide "An edge is two multiplexers".

    .venv312/bin/python presentations/deck/figures/edge_two_muxes_slide.py   # writes edge_two_muxes_slide.png here

What it draws: the edge A → C of the research phase's worked example (journal 02, "neutral variants"; old deck
presentations/slides3, page 3): A is logic cell 0 of tile (10, 12), C is logic cell 0 of tile (11, 12), one tile to
the right. A's output reaches C's tile on a hard-wired neighbour wire (no configuration bits). In C's tile, the
*track multiplexer* of local track ``local_g1_0`` selects "left neighbour, LC 0" (5 bits), and the *LUT-input
multiplexer* of C's input 3 selects that track (5 bits). The bit positions and values are read from bgm's own tables
(``bgm.chip.tables``: ``track_src`` and ``lcin``), so the figure stays true to the code.

Why it matters: an edge costs 10 bits, all in the destination tile, and touches nothing outside it. Palette: deck.css.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, BLUE, ORANGE, ORANGE_T, GREEN = "#14213D", "#5F6878", "#2A78D6", "#EB6834", "#B84A17", "#1B7F5B"
SURF, EDGE, FAINT = "#F7F5EF", "#D3CFC4", "#B9B4A6"


def bits_text(pattern) -> tuple[str, str]:
    """('B4[14] B5[14–17]'-style position text, '1 0 1 0 1' value text) for a list of (row, col, value)."""
    rows: dict[int, list[int]] = {}
    for r, c, _ in pattern:
        rows.setdefault(r, []).append(c)
    parts = []
    for r, cols in rows.items():
        cols = sorted(cols)
        parts.append(f"B{r}[{cols[0]}]" if len(cols) == 1 else f"B{r}[{cols[0]}–{cols[-1]}]")
    return " ".join(parts), " ".join(v for _, _, v in pattern)


def arrow(ax, a, b, color=INK, lw=2.2, ms=22):
    """A straight arrow from point a to point b."""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw))


def mux(ax, x, y, color):
    """A multiplexer symbol (trapezoid, wide side left) centred vertically on y, from x to x + 1.6."""
    ax.add_patch(Polygon([(x, y - 1.5), (x + 1.6, y - 0.8), (x + 1.6, y + 0.8), (x, y + 1.5)], closed=True,
                         fc=color, ec="none"))


def main():
    """Draw the edge and save edge_two_muxes_slide.png next to this script."""
    from bgm.chip.tables import tables

    t = tables()
    track_pat = t.track_src["local_g1_0"][(-1, 0, 0)]
    pin_pat = t.lcin[(0, 3)]["local_g1_0"]
    tpos, tval = bits_text(track_pat)
    ppos, pval = bits_text(pin_pat)

    fig, ax = plt.subplots(figsize=(15, 5.4), dpi=150)
    yc = 5.0
    # the two tiles
    for x0, x1, name in ((0, 7.6, "tile (10, 12)"), (8.4, 31.5, "tile (11, 12): C's tile")):
        ax.add_patch(FancyBboxPatch((x0, 0.3), x1 - x0, 9.6, boxstyle="round,pad=0,rounding_size=0.4", fc=SURF,
                                    ec=EDGE, lw=1.5))
        ax.text(x0 + 0.4, 9.35, name, ha="left", va="center", fontsize=17.5, color=MUTED, fontweight="bold")
    # source LC A
    ax.add_patch(FancyBboxPatch((2.2, yc - 1.0), 3.4, 2.0, boxstyle="round,pad=0,rounding_size=0.25", fc=BLUE,
                                ec="none"))
    ax.text(3.9, yc, "A\nlogic cell 0", ha="center", va="center", fontsize=17.5, color="white", fontweight="bold")
    # hard-wired neighbour wire
    arrow(ax, (5.6, yc), (11.3, yc), color=INK)
    box = {"fc": SURF, "ec": "none", "pad": 2}
    ax.text(8.0, yc + 0.45, "neighbour wire", ha="center", va="bottom", fontsize=16.2, color=INK, bbox=box)
    ax.text(8.0, yc - 0.45, "hard-wired: 0 bits", ha="center", va="top", fontsize=16.2, color=MUTED, bbox=box)
    # track multiplexer
    mx = 11.3
    for dy in (-1.1, 1.1):  # other sources it could pick instead
        ax.plot([mx - 0.9, mx], [yc + dy, yc + dy * 0.8], color=FAINT, lw=1.6)
    mux(ax, mx, yc, ORANGE)
    ax.text(mx + 0.8, yc + 1.75, "picks 1 of 16 sources", ha="center", va="bottom", fontsize=15, color=MUTED)
    ax.text(mx + 0.8, yc + 2.4, "track multiplexer", ha="center", va="bottom", fontsize=17.5, color=ORANGE_T,
            fontweight="bold")
    ax.text(mx + 0.8, yc - 2.0, f"5 bits\n{tval}", ha="center", va="top", fontsize=17.5, color=INK,
            fontweight="bold")
    ax.text(mx + 0.8, yc - 3.25, tpos, ha="center", va="top", fontsize=14.4, color=MUTED)
    # local track
    tx0, tx1 = mx + 1.6, 19.6
    ax.plot([tx0, tx1], [yc, yc], color=ORANGE, lw=5, solid_capstyle="butt")
    ax.text((tx0 + tx1) / 2, yc + 0.4, "local track", ha="center", va="bottom", fontsize=16.2, color=ORANGE_T)
    ax.text((tx0 + tx1) / 2, yc - 0.4, "local_g1_0", ha="center", va="top", fontsize=15, color=MUTED,
            family="monospace")
    # LUT-input multiplexer
    px = tx1
    for dy in (-1.1, 1.1):
        ax.plot([px - 0.9, px], [yc + dy, yc + dy * 0.8], color=FAINT, lw=1.6)
    mux(ax, px, yc, GREEN)
    ax.text(px + 0.8, yc + 1.75, "picks 1 of the tracks it sees", ha="center", va="bottom", fontsize=15, color=MUTED)
    ax.text(px + 0.8, yc + 2.4, "LUT-input multiplexer", ha="center", va="bottom", fontsize=17.5, color=GREEN,
            fontweight="bold")
    ax.text(px + 0.8, yc - 2.0, f"5 bits\n{pval}", ha="center", va="top", fontsize=17.5, color=INK,
            fontweight="bold")
    ax.text(px + 0.8, yc - 3.25, ppos, ha="center", va="top", fontsize=14.4, color=MUTED)
    # destination C
    arrow(ax, (px + 1.6, yc), (25.6, yc), color=INK)
    ax.text(23.6, yc + 0.4, "input 3", ha="center", va="bottom", fontsize=16.2, color=INK)
    ax.add_patch(FancyBboxPatch((25.6, yc - 1.0), 4.6, 2.0, boxstyle="round,pad=0,rounding_size=0.25", fc=BLUE,
                                ec="none"))
    ax.text(27.9, yc, "C: LUT of\nlogic cell 0", ha="center", va="center", fontsize=17.5, color="white",
            fontweight="bold")
    ax.set_xlim(-0.3, 31.8)
    ax.set_ylim(0.1, 10.1)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    out = os.path.join(HERE, "edge_two_muxes_slide.png")
    fig.savefig(out, facecolor="#FCFCFB", bbox_inches="tight", pad_inches=0.12)
    print("wrote", out, tpos, tval, ppos, pval)


if __name__ == "__main__":
    main()
