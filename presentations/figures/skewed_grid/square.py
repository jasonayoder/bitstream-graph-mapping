import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, FancyBboxPatch

C = {"N": "#2f855a", "S": "#805ad5", "E": "#c53030", "W": "#b7791f"}
BAD = "#e53e3e"

def arrow(ax, p, q, c, lw=2.5, ls="-", sA=14, sB=14):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, color=c, lw=lw,
                 linestyle=ls, shrinkA=sA, shrinkB=sB, zorder=5))

def chip(ax, nbrs, title):
    cx, cy = 2, 2
    for x in range(5):
        for y in range(5):
            ax.add_patch(Rectangle((x-.45, y-.45), .9, .9, fc="#f4f4f4", ec="#bbb", zorder=1))
    ax.add_patch(Rectangle((cx-.45, cy-.45), .9, .9, fc="white", ec="black", lw=2.5, zorder=3))
    ax.text(cx, cy, "node\nLC i", ha="center", va="center", fontsize=10, weight="bold", zorder=6)
    for k, (dx, dy, d, grp) in nbrs.items():
        x, y = cx+dx, cy+dy
        ax.add_patch(Rectangle((x-.45, y-.45), .9, .9, fc=C[k], alpha=.18, ec=C[k], lw=2, zorder=3))
        ax.text(x, y+.05, f"{k}\n{d}\n(groups {grp})", ha="center", va="center", fontsize=8.5,
                weight="bold", color=C[k], zorder=6)
        arrow(ax, (x, y), (cx, cy), C[k])
    ax.set_xlim(-.6, 4.6); ax.set_ylim(-.6, 4.6); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=11.5)

def tracks(ax, srcs, assign, title, verdict, vcol):
    # tracks: x positions; groups 0/1 on the left, 2/3 on the right
    tx = {"g0_i": 1, "g1_i": 2, "g2_i": 4, "g3_i": 5}
    ax.add_patch(FancyBboxPatch((.45, .55), 2.1, .9, boxstyle="round,pad=.05", fc="#ebf4ff", ec="#2b6cb0", lw=1.5))
    ax.add_patch(FancyBboxPatch((3.45, .55), 2.1, .9, boxstyle="round,pad=.05", fc="#fff5eb", ec="#c05621", lw=1.5))
    ax.text(1.5, .2, "groups 0/1 accept only\ntop, bot, lft, bnr", ha="center", va="top", fontsize=8.5, color="#2b6cb0")
    ax.text(4.5, .2, "groups 2/3 accept only\nrgt, tnl, tnr, bnl", ha="center", va="top", fontsize=8.5, color="#c05621")
    for t, x in tx.items():
        used = t in assign.values()
        ax.add_patch(Rectangle((x-.38, .7), .76, .6, fc="white" if used else "#eee", ec="#333", zorder=3))
        ax.text(x, 1.0, t if used else f"{t}\n(unused)", ha="center", va="center", fontsize=8.5, zorder=4,
                color="black" if used else "#999")
    for k, (x, d) in srcs.items():
        ax.add_patch(Rectangle((x-.45, 2.6), .9, .6, fc=C[k], alpha=.2, ec=C[k], lw=2, zorder=3))
        ax.text(x, 2.9, f"{k} ({d})", ha="center", va="center", fontsize=9, weight="bold", color=C[k], zorder=4)
        if k in assign:
            arrow(ax, (x, 2.6), (tx[assign[k]], 1.3), C[k], sA=2, sB=2)
        else:
            arrow(ax, (x, 2.6), (1.5, 1.45), BAD, ls="--", sA=2, sB=6)
            ax.text((x+1.5)/2+.15, 2.05, "✗ both\ntaken", color=BAD, fontsize=10, weight="bold", ha="left")
    ax.text(3, 3.75, verdict, ha="center", fontsize=10.5, weight="bold", color=vcol)
    ax.set_xlim(0, 6); ax.set_ylim(-.6, 4.1); ax.axis("off")
    ax.set_title(title, fontsize=11.5)

fig, axs = plt.subplots(2, 2, figsize=(13, 12.5))
chip(axs[0, 0], {"N": (0, 1, "top", "0/1"), "S": (0, -1, "bot", "0/1"),
                 "E": (1, 0, "rgt", "2/3"), "W": (-1, 0, "lft", "0/1")},
     "Regular square grid on the chip\n(every node at the same LC index i)")
tracks(axs[0, 1], {"N": (.8, "top"), "S": (2.0, "bot"), "W": (3.2, "lft"), "E": (4.6, "rgt")},
       {"N": "g0_i", "S": "g1_i", "E": "g2_i"},
       "Square grid: tracks into the node's tile for LC i",
       "3 sources need groups 0/1, which have only 2 tracks → W can't connect", BAD)
chip(axs[1, 0], {"N": (0, 1, "top", "0/1"), "S": (0, -1, "bot", "0/1"),
                 "E": (1, 1, "tnr", "2/3"), "W": (-1, -1, "bnl", "2/3")},
     "Skewed grid on the chip\n(E/W moved to the diagonal)")
tracks(axs[1, 1], {"N": (.9, "top"), "S": (2.1, "bot"), "E": (3.9, "tnr"), "W": (5.1, "bnl")},
       {"N": "g0_i", "S": "g1_i", "E": "g2_i", "W": "g3_i"},
       "Skewed grid: tracks into the node's tile for LC i",
       "2 + 2 sources fit 2 + 2 tracks exactly → all 4 inputs connect", "#2f855a")
fig.text(.5, .015,
         "A neighbour's LC i output enters a tile only on the 4 tracks local_g0_i … local_g3_i, and each direction is wired to only 2 of them.\n"
         "Every layer i has its own 4 tracks, so the same picture holds for all 8 LCs in the tile.",
         ha="center", fontsize=10, color="#555")
plt.tight_layout(rect=(0, .04, 1, 1))
fig.savefig("square_grid_problem.png", dpi=200, bbox_inches="tight")
