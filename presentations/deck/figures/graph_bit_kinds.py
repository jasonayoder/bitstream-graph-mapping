"""Which kinds of configuration bits each graph edit flips (deck slide `graph-edit-bits`).

    python presentations/deck/figures/graph_bit_kinds.py     # writes graph_bit_kinds.png next to this script

One horizontal stacked bar per step of the graph story (journal 02, graph-to-.asc mapping; deck 2 pages 7-14): the
flipped bits of the tile's 864-bit matrix, split by what they configure — truth table (LUT), register (flip-flop
enable), logic-cell input multiplexer, local-track multiplexer, tile clock select. Data:
``presentations/deck/figures/data/story.json`` (per-bit change list with its kind, written by ``slides2/graph_story.py`` with
the legacy compiler). Palette from ``deck/project/deck.css``.
"""

from __future__ import annotations

import collections
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
INK, BODY, MUTED, SURF = "#14213D", "#3E4A5C", "#5F6878", "#FCFCFB"
KINDS = [  # story kind, legend label, colour
    ("lut", "truth table", "#2A78D6"),
    ("dff", "register", "#14213D"),
    ("lcin", "input multiplexer", "#1B7F5B"),
    ("track", "local-track multiplexer", "#EB6834"),
    ("clock", "tile clock", "#9AA3B0"),
]
ROWS = ["1  add node A", "2  add self-edge A → A", "3  add node B (same tile)", "4  add node C (next tile)",
        "5  change C's function", "6  remove edge B → C"]  # fmt: skip


def main():
    """Count the flipped bits per kind for every step and draw the stacked bars."""
    steps = json.load(open(os.path.join(REPO, "presentations", "deck", "figures", "data", "story.json")))["steps"]
    counts = [collections.Counter(c["kind"] for c in s["changes"]) for s in steps]
    fig, ax = plt.subplots(figsize=(1100 / 150, 560 / 150), dpi=150)
    ax.set_facecolor(SURF)
    fig.subplots_adjust(left=0.36, right=0.97, top=0.80, bottom=0.12)
    for i, c in enumerate(counts):
        left = 0
        for k, _, col in KINDS:
            if c[k]:
                ax.barh(i, c[k], left=left, color=col, height=0.62, edgecolor=SURF, linewidth=1.5)
                left += c[k]
        ax.text(left + 0.4, i, str(left), va="center", ha="left", fontsize=12, fontweight="bold", color=INK)
    ax.set_yticks(range(len(ROWS)), ROWS, fontsize=11.5, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 21)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("bits flipped in the tile (of 864)", fontsize=11, color=BODY)
    ax.tick_params(axis="x", labelsize=10, colors=BODY)
    ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#C9C4B8")
    handles = [plt.Rectangle((0, 0), 1, 1, color=col) for _, _, col in KINDS]
    fig.legend(handles, [lab for _, lab, _ in KINDS], loc="upper center", ncol=3, fontsize=10.5, frameon=False,
               bbox_to_anchor=(0.5, 1.0), handlelength=1.2, columnspacing=1.4)  # fmt: skip
    out = os.path.join(HERE, "graph_bit_kinds.png")
    fig.savefig(out, facecolor=SURF)
    print("wrote", out)


if __name__ == "__main__":
    main()
