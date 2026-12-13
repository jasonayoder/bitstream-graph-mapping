"""The 864 configuration bits of one iCE40 logic tile, coloured by function, for the deck's slide "Anatomy of a logic tile".

    .venv312/bin/python presentations/deck/figures/tile_anatomy_slide.py   # writes tile_anatomy_slide.png here

What it draws: the tile's 16 rows × 54 columns of bits (as they appear in the .asc text form of a bitstream), each
coloured by the one function IceStorm's logic-tile database gives it. The classification is the one of the research
phase (legacy/tile_anatomy.py, journal 01 table "Logic tile anatomy"): LUT truth tables 128, LC configuration 32
(flip-flop enable, carry, set/reset), LC input multiplexers 160 (+ 7 LUT-cascade bits that share input 2), local
track multiplexers 160, clock / enable / set-reset select 30, span drivers 120 + span-to-span switches 160, column
buffer 8 + carry-in 2, no function 57 — total 864. The counts printed on the figure are computed here, not typed in.

Why it matters: a graph only needs the LUT, the flip-flop enable, the two kinds of multiplexer and the clock select;
the 280 span-wiring bits are never evolved (only fixed templates use them). Palette: deck.css.
"""

from __future__ import annotations

import os
import re
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED = "#14213D", "#5F6878"
COL = {
    "lut": "#2A78D6",
    "lccfg": "#14213D",
    "lcin": "#1B7F5B",
    "track": "#EB6834",
    "global": "#F2A77F",
    "plumb": "#8C93A0",
    "span": "#D3CFC4",
    "unused": "#F1EFE9",
}


def category(e) -> str:
    """The function of one IceStorm database entry (same rules as legacy/tile_anatomy.py)."""
    kind = e[1]
    if kind.startswith("LC_"):
        return "lc"
    if kind == "routing":
        return "span"
    if kind in ("ColBufCtrl", "CarryInSet"):
        return "plumb"
    if kind == "NegClk":
        return "global"
    d = e[3]
    if d.startswith("lutff_global") or d.startswith("glb2local"):
        return "global"
    if re.match(r"lutff_\d/in_", d):
        return "lcin"
    if d.startswith("local_g"):
        return "track"
    if re.match(r"sp(4|12)", d):
        return "span"
    if d.startswith("carry_in_mux"):
        return "plumb"
    raise ValueError(e)


def grid_of_functions():
    """16 × 54 grid of function names, one per bit of a logic tile."""
    from bgm.chip.env import icebox

    grid = [["unused"] * 54 for _ in range(16)]
    for e in icebox.logictile_5k_db:
        c = category(e)
        if e[1] == "buffer" and e[2].endswith("/lout"):
            c = "lcin"  # LUT cascade: a second source for LC input 2
        for b in e[0]:
            m = re.match(r"!?B(\d+)\[(\d+)\]", b)
            r, col = int(m.group(1)), int(m.group(2))
            if c == "lc":
                bitnum = (col - 36) + 10 * (r % 2)
                grid[r][col] = "lccfg" if bitnum in (8, 9, 18, 19) else "lut"
            else:
                grid[r][col] = c
    return grid


def main():
    """Draw the tile and save tile_anatomy_slide.png next to this script."""
    grid = grid_of_functions()
    n = Counter(v for row in grid for v in row)
    assert sum(n.values()) == 864
    fig, ax = plt.subplots(figsize=(14.5, 5.6), dpi=150)
    for r in range(16):
        for c in range(54):
            ax.add_patch(Rectangle((c + 0.06, r + 0.06), 0.88, 0.88, fc=COL[grid[r][c]], ec="none"))
    for r in range(16):
        ax.text(-0.4, r + 0.5, f"B{r}", ha="right", va="center", fontsize=12.5, color=MUTED)
    for i in range(8):
        ax.text(54.4, 2 * i + 1, f"LC{i}", va="center", fontsize=15, color=INK)
    for c in range(0, 54, 4):
        ax.text(c + 0.5, 16.25, str(c), ha="center", va="top", fontsize=12.5, color=MUTED)
    lcin = n["lcin"]
    brackets = [  # (first col, last col, tier, label, colour, label alignment)
        (0, 2, 1, f"clock select {n['global']}", "#B84A17", "left"),
        (14, 25, 0, f"track multiplexers {n['track']}", "#B84A17", "center"),
        (26, 35, 1, f"input multiplexers {lcin - 7} (+7)", COL["lcin"], "center"),
        (36, 43, 0, f"LUT truth tables {n['lut']}", COL["lut"], "center"),
        (44, 45, 1, f"LC config {n['lccfg']}", INK, "left"),
    ]
    for a, b, tier, label, color, ha in brackets:
        y = -0.7 - 2.0 * tier
        ax.plot([a + 0.1, a + 0.1, b + 0.9, b + 0.9], [y + 0.5, y, y, y + 0.5], color=color, lw=2.2)
        x = (a + b + 1) / 2 if ha == "center" else a + 0.1
        ax.text(x, y - 0.25, label, ha=ha, va="bottom", fontsize=17, color=color, fontweight="bold")
    # key for the bits that are not bracketed
    kx = 0
    for key, label in (
        ("span", f"span wiring {n['span']} (never evolved)"),
        ("plumb", f"column buffer, carry-in {n['plumb']}"),
        ("unused", f"no function {n['unused']}"),
    ):
        ax.add_patch(Rectangle((kx, 17.9), 0.9, 0.9, fc=COL[key], ec="#B9B4A6" if key == "unused" else "none"))
        ax.text(kx + 1.3, 18.35, label, va="center", fontsize=16, color=INK)
        kx += 20.5
    ax.set_xlim(-2.2, 57.5)
    ax.set_ylim(19.3, -5.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    out = os.path.join(HERE, "tile_anatomy_slide.png")
    fig.savefig(out, facecolor="#FCFCFB", bbox_inches="tight", pad_inches=0.12)
    print("wrote", out, dict(n))


if __name__ == "__main__":
    main()
