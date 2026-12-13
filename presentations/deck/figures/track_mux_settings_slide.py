"""The 16 settings of one local-track multiplexer, local vs span-wire sources: the figure for the deck's slide "Raw bits
are dangerous; genes are safe".

    .venv312/bin/python presentations/deck/figures/track_mux_settings_slide.py   # writes track_mux_settings_slide.png

What it draws: every setting of the multiplexer that feeds local track ``local_g0_0`` of a logic tile, read from
IceStorm's logic-tile database (through ``bgm.chip.env.icebox``): its 5 bits (B0[14], B1[14], B1[15], B1[16] and the
enable bit B1[17]) and the wire each pattern connects. Only 5 of the 16 enabled settings pick a local source (the
tile's own logic cell 0 or logic cell 0 of the bottom, bottom-right, left or top neighbour, blue); the other 11 pick
a long span wire that leaves the tile (orange). So a random bit pattern with the enable bit set reaches outside the
tile 11 times in 16 (journal 02, "Mux encodings"; old deck presentations/slides, page 13). Palette: deck.css.
"""

from __future__ import annotations

import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, BLUE, ORANGE = "#14213D", "#5F6878", "#2A78D6", "#EB6834"
NICE = {"lutff_0/out": "own cell 0", "neigh_op_bnr_0": "bottom-right", "neigh_op_bot_0": "bottom",
        "neigh_op_lft_0": "left", "neigh_op_top_0": "top"}


def tint(hexc: str, a: float) -> str:
    """hexc mixed with white (a = 1: hexc, a = 0: white)."""
    rgb = [int(hexc[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(255 - (255 - v) * a):02x}" for v in rgb)


def main():
    """Draw the 16 settings in two columns and save track_mux_settings_slide.png next to this script."""
    from bgm.chip.env import icebox

    ents = [e for e in icebox.logictile_5k_db if e[1] == "buffer" and e[3] == "local_g0_0"]
    ents.sort(key=lambda e: (e[2] not in NICE, list(NICE).index(e[2]) if e[2] in NICE else 0, e[2]))
    order = [re.sub("!", "", b) for b in ents[0][0]]
    fig, ax = plt.subplots(figsize=(10.2, 5.7), dpi=150)
    for n, e in enumerate(ents):
        col, row = divmod(n, 8)
        x0, y0 = col * 8.2, 1.4 + row * 1.05
        local = e[2] in NICE
        color = BLUE if local else ORANGE
        pat = {re.sub("!", "", b): "0" if b.startswith("!") else "1" for b in e[0]}
        for j, b in enumerate(order):
            v = pat[b]
            ax.add_patch(Rectangle((x0 + j * 0.8 + 0.04, y0 + 0.04), 0.72, 0.9, fc=color if v == "1" else
                                   tint(color, 0.16), ec="none"))
            ax.text(x0 + j * 0.8 + 0.4, y0 + 0.5, v, ha="center", va="center", fontsize=13, fontweight="bold",
                    color="white" if v == "1" else MUTED)
        label = NICE.get(e[2], e[2])
        ax.text(x0 + 4.2, y0 + 0.5, label, va="center", fontsize=13.5, color=INK,
                fontweight="bold" if local else "normal", family="DejaVu Sans" if local else "monospace")
    for x, color, label in ((0, BLUE, "5 local sources: stay in the tile"),
                            (8.2, ORANGE, "11 span wires: leave the tile")):
        ax.add_patch(Rectangle((x, 0.0), 0.7, 0.7, fc=color, ec="none"))
        ax.text(x + 1.0, 0.35, label, fontsize=14, color=INK, fontweight="bold", va="center")
    ax.text(0, 10.1, "16 settings of track local_g0_0 · 5 bits each, the last bit = enable", fontsize=12.5,
            color=MUTED, va="center")
    ax.set_xlim(-0.1, 16.4)
    ax.set_ylim(10.6, -0.2)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    out = os.path.join(HERE, "track_mux_settings_slide.png")
    fig.savefig(out, facecolor="#FCFCFB", bbox_inches="tight", pad_inches=0.12)
    print("wrote", out, order)


if __name__ == "__main__":
    main()
