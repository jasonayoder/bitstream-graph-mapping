"""The two track rules and the input-pin reach of an iCE40 logic tile: the figure for the deck's slide "Two rules decide
what can ride where".

    .venv312/bin/python presentations/deck/figures/track_rules_slide.py   # writes track_rules_slide.png here

What it draws, all computed from bgm's own tables (``bgm.chip.tables``, built from IceStorm's database):
- Rule 1 (index): the 32 local tracks ``local_gG_i`` (group G = 0..3, index i = 0..7); the output of logic cell i —
  in this tile or a neighbour — can only ride on the 4 tracks with index i (shown for i = 6, ``sig_tracks``).
- Rule 2 (direction): from one neighbour direction only 2 of those 4 tracks are reachable: groups 0/1 (blue) from
  top, bottom, left and bottom-right; groups 2/3 (orange) from right, top-left, top-right and bottom-left; the tile's
  own cells reach all 4 (``track_src``). Same colours as the zigzag slide (docs/learn/figures/zigzag_why.png).
- Input reach: which tracks each LUT input (in_0..in_3) of a logic cell can select (``lcin``): in_0 and in_2 see one
  half, in_1 and in_3 the other (in_3 also loses one track to the carry chain).
Journal 02 (graph → .asc mapping, "Mux encodings") states the same rules in words. Palette: deck.css.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, BLUE, ORANGE, GREEN = "#14213D", "#5F6878", "#2A78D6", "#EB6834", "#1B7F5B"
SURF, EDGE = "#F1EFE9", "#D3CFC4"
NAMES = {(0, 1): "top", (0, -1): "bottom", (-1, 0): "left", (1, 0): "right", (-1, 1): "top-left",
         (1, 1): "top-right", (-1, -1): "bottom-left", (1, -1): "bottom-right"}


def group_color(g: int) -> str:
    """Blue for track groups 0/1, orange for groups 2/3."""
    return BLUE if g < 2 else ORANGE


def main():
    """Draw the three panels and save track_rules_slide.png next to this script."""
    from bgm.chip.tables import tables

    t = tables()
    fig, ax = plt.subplots(figsize=(12, 6.6), dpi=150)
    # ---- Rule 1: 4 groups x 8 indices, the tracks of LC 6 highlighted
    x0, y0 = 2.6, 1.6
    lc6 = set(t.sig_tracks[(0, 0, 6)])
    ax.text(0.0, 0.2, "Rule 1 · index: cell 6 → tracks _6", fontsize=19, color=INK,
            fontweight="bold", va="center")
    for i in range(8):
        ax.text(x0 + i + 0.5, y0 - 0.35, f"_{i}", ha="center", va="center", fontsize=15, color=MUTED)
    for g in range(4):
        ax.text(x0 - 0.2, y0 + g + 0.5, f"group {g}", ha="right", va="center", fontsize=15, color=MUTED)
        for i in range(8):
            on = f"local_g{g}_{i}" in lc6
            ax.add_patch(Rectangle((x0 + i + 0.05, y0 + g + 0.05), 0.9, 0.9, fc=group_color(g) if on else SURF,
                                   ec="none"))
            ax.text(x0 + i + 0.5, y0 + g + 0.5, f"{g}.{i}", ha="center", va="center", fontsize=13.5,
                    color="white" if on else MUTED, fontweight="bold" if on else "normal")
    # ---- Rule 2: the 3x3 neighbourhood, coloured by the groups a direction can use
    bx, by, s = 13.6, 1.4, 1.72
    ax.text(bx - 0.3, 0.2, "Rule 2 · direction", fontsize=19, color=INK,
            fontweight="bold", va="center")
    for (dx, dy), name in NAMES.items():
        groups = sorted({int(tr[7]) for tr in t.sig_tracks[(dx, dy, 0)]})
        col = group_color(groups[0])
        x, y = bx + (dx + 1) * s, by + (1 - dy) * s
        ax.add_patch(Rectangle((x + 0.05, y + 0.05), s - 0.1, s - 0.1, fc=col, ec="none"))
        ax.text(x + s / 2, y + s / 2, name.replace("-", "\n"), ha="center",
                va="center", fontsize=13, color="white", fontweight="bold", linespacing=0.95)
    x, y = bx + s, by + s
    ax.add_patch(Rectangle((x + 0.05, y + 0.05), s - 0.1, s - 0.1, fc="white", ec=INK, lw=1.5))
    ax.text(x + s / 2, y + s / 2, "own\n(all 4)", ha="center", va="center", fontsize=13, color=INK)
    lx = bx + 3 * s + 0.4
    ax.add_patch(Rectangle((lx, by + 0.75), 0.6, 0.6, fc=BLUE, ec="none"))
    ax.text(lx + 0.85, by + 1.05, "groups\n0, 1", va="center", fontsize=15, color=INK)
    ax.add_patch(Rectangle((lx, by + 2.15), 0.6, 0.6, fc=ORANGE, ec="none"))
    ax.text(lx + 0.85, by + 2.45, "groups\n2, 3", va="center", fontsize=15, color=INK)
    # ---- Input reach: in_0..in_3 x 32 tracks
    cx, cy = 2.6, 8.9
    ax.text(0.0, 7.2, "Each LUT input sees half of the 32 tracks", fontsize=19, color=INK,
            fontweight="bold", va="center")
    w = 0.66
    for g in range(4):
        ax.text(cx + (g * 8 + 4) * w, cy - 0.75, f"group {g}", ha="center", va="center", fontsize=15,
                color=group_color(g), fontweight="bold")
        for i in range(8):
            ax.text(cx + (g * 8 + i + 0.5) * w, cy - 0.25, str(i), ha="center", va="center", fontsize=12,
                    color=MUTED)
    for k in range(4):
        reach = set(t.lcin[(0, k)])
        ax.text(cx - 0.2, cy + k * w * 1.1 + w / 2, f"in_{k}", ha="right", va="center", fontsize=16,
                color=INK)
        for g in range(4):
            for i in range(8):
                on = f"local_g{g}_{i}" in reach
                ax.add_patch(Rectangle((cx + (g * 8 + i) * w + 0.04, cy + k * w * 1.1 + 0.04), w - 0.08, w - 0.08,
                                       fc=GREEN if on else SURF, ec="none"))
    ax.set_xlim(-0.2, 24.4)
    ax.set_ylim(cy + 4 * w * 1.1 + 0.2, -0.4)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    out = os.path.join(HERE, "track_rules_slide.png")
    fig.savefig(out, facecolor="#FCFCFB", bbox_inches="tight", pad_inches=0.12)
    print("wrote", out)


if __name__ == "__main__":
    main()
