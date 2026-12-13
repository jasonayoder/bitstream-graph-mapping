"""The iCE40UP5K floorplan for the deck's slide "The UP5K is a grid of typed tiles" (Part 2).

    .venv312/bin/python presentations/deck/figures/chip_floorplan_slide.py   # writes chip_floorplan_slide.png here

What it draws: every tile of the chip at its (x, y) position, coloured by type, with the tile types and counts read
from IceStorm's chip database through bgm (``bgm.chip.env.empty_chip``): 660 logic tiles, two RAM columns (x = 6 and
19) that split the logic into three islands, IO tiles along the top and bottom edge, DSP and IPCON tiles at the sides.
It also marks the standard 8×8 grid (``fabric8``, tiles x 10..17, y 23..30) and the IO tiles of the three pins every
experiment uses (26 input, 27 output at tile (18, 31); 35 clock at tile (12, 31); journal 03, IO template).

Why a separate figure: docs/learn/figures/chip_floorplan.png shows the same data but its labels are too small at slide
size; this version has large labels and no legend (the slide's text carries the key). Palette: deck.css.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED = "#14213D", "#5F6878"
LOGIC, RAM, IO, OTHER = "#9CC1EE", "#F2B48F", "#8FCFB4", "#D5D2C8"


def main():
    """Draw the floorplan and save chip_floorplan_slide.png next to this script."""
    from bgm.chip.env import empty_chip

    ic = empty_chip()
    other = [t for d in ic.dsp_tiles for t in d] + list(ic.ipcon_tiles)
    kinds = [
        (ic.logic_tiles, LOGIC),
        (list(ic.ramb_tiles) + list(ic.ramt_tiles), RAM),
        (ic.io_tiles, IO),
        (other, OTHER),
    ]
    fig, ax = plt.subplots(figsize=(7.4, 6.8), dpi=150)
    for tiles, color in kinds:
        for x, y in tiles:
            ax.add_patch(Rectangle((x - 0.45, y - 0.45), 0.9, 0.9, fc=color, ec="white", lw=0.4))
    ax.add_patch(Rectangle((9.5, 22.5), 8, 8, fill=False, ec=INK, lw=2.4))
    ax.text(13.5, 21.6, "standard 8×8 grid", ha="center", va="top", fontsize=18.2, color=INK, fontweight="bold",
            bbox={"fc": "white", "ec": "none", "pad": 2})
    for (x, y), txt, dx in (((18, 31), "pins 26, 27", 2.5), ((12, 31), "pin 35 (clock)", -9.5)):
        ax.annotate(
            txt,
            xy=(x, y + 0.3),
            xytext=(x + dx, y + 3.0),
            fontsize=18.2,
            color=INK,
            arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.4},
        )
    # islands under the chip: logic columns 1-5, 7-18, 20-24
    for a, b, n in ((1, 5, 5), (7, 18, 12), (20, 24, 5)):
        ax.plot([a - 0.4, b + 0.4], [-1.4, -1.4], color=INK, lw=1.6)
        for e in (a - 0.4, b + 0.4):
            ax.plot([e, e], [-1.4, -1.0], color=INK, lw=1.6)
        ax.text((a + b) / 2, -1.9, f"{n} wide", ha="center", va="top", fontsize=17.5, color=INK)
    for x in (6, 19):
        ax.annotate(f"RAM x = {x}", xy=(x, -0.5), xytext=(x, -4.6), ha="center", va="center", fontsize=17.5,
                    color="#B84A17", fontweight="bold", arrowprops={"arrowstyle": "-", "color": "#B84A17", "lw": 1.2})
    # key at the right
    ky = 27.5
    for color, label in ((LOGIC, "logic tile × 660"), (RAM, "RAM × 60"), (IO, "IO × 48"), (OTHER, "DSP, IPCON")):
        ax.add_patch(Rectangle((27.0, ky - 0.45), 0.9, 0.9, fc=color, ec="none"))
        ax.text(28.4, ky, label, va="center", fontsize=18.2, color=INK)
        ky -= 2.6
        ax.set_xlim(-1.6, 38.5)
    ax.set_ylim(-5.6, ic.max_y + 4.2)
    ax.set_aspect("equal")
    ax.axis("off")
    for y in (0, 10, 20, 30):
        ax.text(-0.9, y, str(y), ha="right", va="center", fontsize=15.4, color=MUTED)
    fig.subplots_adjust(left=0.03, right=0.99, top=0.99, bottom=0.01)
    out = os.path.join(HERE, "chip_floorplan_slide.png")
    fig.savefig(out, facecolor="#FCFCFB", bbox_inches="tight", pad_inches=0.12)
    print("wrote", out)


if __name__ == "__main__":
    main()
