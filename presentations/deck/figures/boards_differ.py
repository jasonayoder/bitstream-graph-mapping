"""Figure for the deck slide "boards-differ": the same evolved bitstreams run at different speeds on boards A-I.

Left: the frequency of the evolved input-free oscillator (VarMax run 1) on each board, read digitally (rising-edge
rate), from the table in results/2026-12-07_cross_board/README.md (journal 24, part C). Right: 50 varied genomes of
the same evolution run, each measured on all nine boards (results/2026-12-07_cross_board/genomes_summary.json,
edges per ms): each dot is one genome's frequency on that board divided by its frequency on board I; the bar is the
median (0.94, 0.67, 0.23, 0.67, 1.15, 0.92, 0.65, 0.96, 1). Board C is highlighted.

Run: .venv312/bin/python presentations/deck/figures/boards_differ.py  (writes the PNG next to this file)
"""

import json
import os
import random
import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DATA = os.path.join(REPO, "results", "2026-12-07_cross_board", "genomes_summary.json")
INK, BODY, MUTED, GRID = "#14213D", "#3E4A5C", "#5F6878", "#E4E1D8"
BLUE, ORANGE, BG = "#2A78D6", "#EB6834", "#FCFCFB"
# the evolved oscillator's frequency per board (MHz), results/2026-12-07_cross_board/README.md
OSC_MHZ = {"A": 17.55, "B": 11.89, "C": 5.58, "D": 12.74, "E": 19.87, "F": 16.42, "G": 11.96, "H": 16.95, "I": 17.30}


def main():
    """Draw both panels and save boards_differ.png (150 dpi)."""
    d = json.load(open(DATA))
    boards, e = d["boards"], d["edges_per_ms"]
    ref = e[boards.index("I")]
    plt.rcParams.update({"font.size": 14, "axes.edgecolor": MUTED, "xtick.color": BODY, "ytick.color": BODY})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.75), dpi=150, facecolor=BG, gridspec_kw={"wspace": 0.38})
    for ax in (a1, a2):
        ax.set_facecolor(BG)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(length=0, axis="x")
    x = range(len(boards))
    cols = [ORANGE if b == "C" else BLUE for b in boards]
    a1.bar(x, [OSC_MHZ[b] for b in boards], color=cols, width=0.72)
    a1.set_xticks(list(x), boards)
    a1.set_ylabel("MHz", color=BODY)
    a1.set_ylim(0, 22)
    a1.grid(axis="y", color=GRID, lw=1)
    a1.set_axisbelow(True)
    a1.set_title("one oscillator", fontsize=14, color=INK, loc="left")
    a1.text(boards.index("C"), OSC_MHZ["C"] + 0.6, "5.6", ha="center", fontsize=12, color=BODY)
    rng = random.Random(3)
    for i, (b, row) in enumerate(zip(boards, e)):
        r = [v / w for v, w in zip(row, ref)]
        a2.scatter([i + rng.uniform(-0.22, 0.22) for _ in r], r, s=10, color=cols[i], alpha=0.55, lw=0)
        m = statistics.median(r)
        a2.plot([i - 0.34, i + 0.34], [m, m], color=INK, lw=2.4)
    a2.set_xticks(list(x), boards)
    a2.set_ylabel("speed ÷ speed on board I", color=BODY)
    a2.set_ylim(0, 1.75)
    a2.set_yticks([0, 0.5, 1.0, 1.5])
    a2.grid(axis="y", color=GRID, lw=1)
    a2.set_axisbelow(True)
    a2.set_title("50 genomes (bar = median)", fontsize=14, color=INK, loc="left")
    fig.subplots_adjust(left=0.09, right=0.99, bottom=0.1, top=0.9)
    out = os.path.join(HERE, "boards_differ.png")
    fig.savefig(out, dpi=150, facecolor=BG)
    print("wrote", out)


if __name__ == "__main__":
    main()
