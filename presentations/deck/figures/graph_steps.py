"""Six small graph edits and how many configuration bits each one flips (deck slide `graph-edits`).

    python presentations/deck/figures/graph_steps.py     # writes graph_steps.png next to this script

Draws the six steps of the graph story of deck 2 (journal 02, graph-to-.asc mapping): one node A, a self-edge,
node B in the same tile, node C in the next tile, a new function for C, removal of the edge B -> C. Each panel shows
the two logic tiles (logic cells 0 and 1 only; all nodes are registered) and the number of bits that changed in the
tile's 864-bit matrix. Data: ``presentations/deck/figures/data/story.json`` (written by ``slides2/graph_story.py`` with the
legacy compiler, every step decompiled and simulated: equal, 0 mismatches). Palette from ``deck/project/deck.css``.
"""

from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
INK, BODY, MUTED = "#14213D", "#3E4A5C", "#5F6878"
BLUE, ORANGE, ORANGE_TEXT = "#2A78D6", "#EB6834", "#B84A17"
PAPER2, SURF, GREY = "#ECE8DD", "#FCFCFB", "#9AA3B0"

# node positions in panel coordinates: tile 1 = (10, 12), tile 2 = (11, 12); LC0 upper slot, LC1 lower slot
POS = {"A": (3.1, 3.0), "B": (3.1, 1.4), "C": (4.75, 3.0)}
TITLES = ["One node", "Add a self-edge", "Node B, same tile", "Node C, next tile", "Change C's function",
          "Remove edge B → C"]  # fmt: skip


def label(text: str) -> str:
    """'A = DFF(NOT A)' -> 'NOT A' (every node in the story is registered, said once in the caption)."""
    f = text.split("=", 1)[1].strip()
    return f[4:-1] if f.startswith("DFF(") else f


def edges(graph: dict) -> list:
    """All (source, destination) pairs of a story graph."""
    return [(s, d) for d, n in graph.items() for s in n["inputs"]]


def node(ax, k, text, new):
    """A node circle with its letter and its function label to the left (or right, for C)."""
    x, y = POS[k]
    col = BLUE if new else GREY
    ax.add_patch(plt.Circle((x, y), 0.27, color=col, zorder=4))
    ax.text(x, y, k, ha="center", va="center", color="white", fontsize=13, fontweight="bold", zorder=5)
    if k == "C":
        ax.text(x + 0.38, y, text, ha="left", va="center", fontsize=10.5, color=INK if new else BODY,
                fontweight="bold" if new else "normal")  # fmt: skip
    else:
        ax.text(x - 0.38, y, text, ha="right", va="center", fontsize=10.5, color=INK if new else BODY,
                fontweight="bold" if new else "normal")  # fmt: skip


def arrow(ax, s, d, col, dashed=False, lw=2.2):
    """An edge between two nodes; a self-edge is a small loop above the node."""
    if s == d:
        x, y = POS[s]
        ax.add_patch(Arc((x + 0.3, y + 0.3), 0.5, 0.5, theta1=-60, theta2=170, color=col, lw=lw, zorder=3))
        a = FancyArrowPatch((x + 0.36, y + 0.06), (x + 0.24, y + 0.02), arrowstyle="-|>", mutation_scale=13,
                            color=col, lw=lw, zorder=3, shrinkA=0, shrinkB=0)  # fmt: skip
    else:
        (x0, y0), (x1, y1) = POS[s], POS[d]
        rad = 0.45 if x0 == x1 else 0.0
        a = FancyArrowPatch((x0, y0), (x1, y1), connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>",
                            mutation_scale=14, color=col, lw=lw, shrinkA=13, shrinkB=13, zorder=3,
                            linestyle=(0, (3, 2)) if dashed else "-")  # fmt: skip
    ax.add_patch(a)


def panel(ax, i, step, prev):
    """One step: title, two tiles with LC0/LC1 slots, the graph, and the number of flipped bits."""
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.05, 0.05), 9.9, 4.9, boxstyle="round,pad=0,rounding_size=0.25", fc=SURF,
                                ec="#DDD8CC", lw=1))  # fmt: skip
    ax.text(0.35, 4.45, f"{i + 1}", fontsize=17, fontweight="bold", color=BLUE, va="center")
    ax.text(0.9, 4.45, TITLES[i], fontsize=13.5, fontweight="bold", color=INK, va="center")
    for x0, name in ((0.3, "tile (10, 12)"), (4.05, "tile (11, 12)")):
        ax.add_patch(FancyBboxPatch((x0, 0.75), 3.5, 3.05, boxstyle="round,pad=0,rounding_size=0.12", fc=PAPER2,
                                    ec="none"))  # fmt: skip
        ax.text(x0 + 1.75, 0.42, name, ha="center", va="center", fontsize=10, color=MUTED)
        for y in (3.0, 1.4):
            ax.add_patch(FancyBboxPatch((x0 + 0.1, y - 0.42), 3.3, 0.84, boxstyle="round,pad=0,rounding_size=0.08",
                                        fc="white", ec="none"))  # fmt: skip
    g, pg = step["graph"], (prev["graph"] if prev else {})
    new_nodes = set(step["new_nodes"]) | set(step["changed_fn"])
    new_edges = {tuple(e) for e in step["new_edges"]}
    for s, d in edges(g):
        arrow(ax, s, d, INK if (s, d) in new_edges else GREY, lw=2.6 if (s, d) in new_edges else 1.8)
    for s, d in step["removed_edges"]:
        arrow(ax, s, d, ORANGE, dashed=True)
    for k in g:
        node(ax, k, label(step["labels"][k]), k in new_nodes)
    n = len(step["changes"])  # one entry per flipped bit of the tile matrix
    ax.text(8.8, 2.55, str(n), ha="center", va="center", fontsize=34, fontweight="bold", color=ORANGE_TEXT)
    ax.text(8.8, 1.45, "bits flip", ha="center", va="center", fontsize=12, color=BODY)


def main():
    """Draw the six panels (3 × 2) and save graph_steps.png."""
    story = json.load(open(os.path.join(REPO, "presentations", "deck", "figures", "data", "story.json")))
    steps = story["steps"]
    fig, axes = plt.subplots(2, 3, figsize=(1664 / 150, 520 / 150), dpi=150)
    fig.subplots_adjust(left=0.004, right=0.996, top=0.99, bottom=0.01, wspace=0.03, hspace=0.06)
    for i, ax in enumerate(axes.flat):
        panel(ax, i, steps[i], steps[i - 1] if i else None)
    out = os.path.join(HERE, "graph_steps.png")
    fig.savefig(out, facecolor=SURF)
    print("wrote", out)


if __name__ == "__main__":
    main()
