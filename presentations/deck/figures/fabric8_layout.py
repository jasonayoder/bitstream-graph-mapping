"""The standard fabric `twoin` fabric8 on the chip, and how the pin gene picks the output node (deck slide
`fabric8-standard`).

    python presentations/deck/figures/fabric8_layout.py     # writes fabric8_layout.png next to this script

Left: the corner of the iCE40UP5K around the 8×8 grid, drawn at the real tiles (x right, y up) from bgm's own mode
code (``TwoIn(preset="fabric8", inputs="news_own_zero", output="pin_gene")``: ``tile``, ``in_node``,
``output_candidates``) and its cached template (``out_routes``: the precomputed route of each candidate output node to
pin 27; two are drawn through the tiles their wires pass). Right: the worked pin-gene example of
``docs/learn/encoding.md`` (gene 0110 1100 -> row 2, column 4), decoded with ``gray_to_int``/``pin_node``.
Palette from ``deck/project/deck.css``.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

from bgm.modes import get_mode  # noqa: E402
from bgm.modes.twoin import gray_to_int  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, BODY, MUTED, SURF = "#14213D", "#3E4A5C", "#5F6878", "#FCFCFB"
BLUE, ORANGE, ORANGE_TEXT, GREEN = "#2A78D6", "#EB6834", "#B84A17", "#1B7F5B"
NODE, LOGIC, RAM, IO = "#CFE0F5", "#ECE8DD", "#F6D2BF", "#CDE8DA"
GENE = [0, 1, 1, 0, 1, 1, 0, 0]


def main():
    """Draw the chip corner with the grid, input, two output routes, and the pin-gene example."""
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    tm = m.template(log=lambda *a: None)
    fig = plt.figure(figsize=(1100 / 150, 560 / 150), dpi=150)
    ax = fig.add_axes([0.01, 0.02, 0.50, 0.96])
    ax.set_xlim(8.1, 19.6)
    ax.set_ylim(21.0, 32.0)
    ax.set_aspect("equal")
    ax.axis("off")
    node_tiles = {m.tile(u, v): (u, v) for u in range(m.W) for v in range(m.H)}
    ex = m.pin_node(GENE)
    for x in range(9, 20):
        for y in range(22, 32):
            if y == 31:
                fc = IO
            elif x == 19:
                fc = RAM
            elif (x, y) in node_tiles:
                fc = NODE
            else:
                fc = LOGIC
            ax.add_patch(Rectangle((x - 0.46, y - 0.46), 0.92, 0.92, fc=fc, ec="none"))
    for (x, y), uv in node_tiles.items():
        if uv == m.in_node:
            ax.add_patch(Rectangle((x - 0.46, y - 0.46), 0.92, 0.92, fc=ORANGE, ec="none"))
            ax.text(x, y, "in", ha="center", va="center", fontsize=9, color="white", fontweight="bold")
        else:
            ax.add_patch(plt.Circle((x, y), 0.13, color=BLUE if uv in ((7, 7), ex) else "#8DB3E2", zorder=3))
    # grid indices: columns below the grid, rows to its left
    for u in range(m.W):
        ax.text(m.tile(u, 0)[0], 22.0, str(u), ha="center", va="center", fontsize=9, color=MUTED)
    for v in range(m.H):
        ax.text(9.0, m.tile(0, v)[1], str(v), ha="center", va="center", fontsize=9, color=MUTED)
    ax.text(13.5, 21.3, "grid column", ha="center", va="center", fontsize=9, color=MUTED)
    ax.text(8.35, 26.5, "grid row", ha="center", va="center", fontsize=9, color=MUTED, rotation=90)
    # pins in the IO row
    ax.text(12, 31.72, "pin 35 (clock)", ha="center", va="center", fontsize=9, color=BODY)
    ax.text(18, 31.72, "pins 26, 27", ha="center", va="center", fontsize=9, color=BODY)
    ax.text(19, 26.5, "RAM", ha="center", va="center", fontsize=9, color=ORANGE_TEXT, rotation=90)
    # two precomputed output routes, drawn through the tiles their wires pass
    for node, col, dx in (((7, 7), INK, -0.12), (ex, GREEN, 0.12)):
        hops = []
        for x, y, _ in tm["out_routes"][node]:
            if not hops or hops[-1] != (x, y):
                hops.append((x, y))
        xs, ys = zip(*hops)  # the shared last column is drawn side by side (offset dx) so both routes stay visible
        xs = [x + dx if x == 18 else x for x in xs]
        ax.plot(xs, ys, color=col, lw=2.2, zorder=4, solid_capstyle="round")
        ax.annotate("", xy=(18 + dx, 30.5), xytext=(18 + dx, 30.0), arrowprops=dict(arrowstyle="-|>", color=col, lw=2.2),
                    zorder=5)  # fmt: skip
    # the input enters the corner node's tile from the IO tile
    ax.annotate("", xy=(17.2, 30.2), xytext=(17.8, 30.75), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2.2))

    # right: the worked pin-gene example
    bx = fig.add_axes([0.53, 0.02, 0.46, 0.96])
    bx.set_xlim(0, 10)
    bx.set_ylim(0, 10)
    bx.axis("off")
    bx.text(0.1, 9.35, "Pin gene: 8 bits, Gray code", fontsize=12, fontweight="bold", color=INK)
    for i, b in enumerate(GENE):
        x0 = 0.2 + i * 1.12 + (0.35 if i >= 4 else 0)
        bx.add_patch(FancyBboxPatch((x0, 7.15), 0.9, 1.15, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc=BLUE if b else "white", ec="#C9C4B8", lw=1))  # fmt: skip
        bx.text(x0 + 0.45, 7.72, str(b), ha="center", va="center", fontsize=12, fontweight="bold",
                color="white" if b else INK)  # fmt: skip
    bx.text(2.35, 6.65, "row field", ha="center", fontsize=10, color=BODY)
    bx.text(7.2, 6.65, "column field", ha="center", fontsize=10, color=BODY)
    r, c = gray_to_int(GENE[:4]), gray_to_int(GENE[4:])
    lines = [
        (f"row:  0110 = {r}  →  {r} × 8 ÷ 16 = {r * 8 // 16}", INK),
        (f"column:  1100 = {c}  →  {c} × 8 ÷ 16 = {c * 8 // 16}", INK),
        (f"node (column {ex[0]}, row {ex[1]}) drives pin 27", GREEN),
    ]
    for k, (t, col) in enumerate(lines):
        bx.text(0.2, 5.45 - k * 1.05, t, fontsize=11, color=col, fontweight="bold" if k == 2 else "normal")
    bx.text(0.2, 1.75, "Gray code: the next row or column\nis always one bit flip away.", fontsize=10.5,
            color=BODY, linespacing=1.3)  # fmt: skip
    bx.text(0.2, 0.35, f"{len(m.output_candidates())} output nodes, each with its own route", fontsize=10.5,
            color=BODY)  # fmt: skip
    out = os.path.join(HERE, "fabric8_layout.png")
    fig.savefig(out, facecolor=SURF)
    print("wrote", out)


if __name__ == "__main__":
    main()
