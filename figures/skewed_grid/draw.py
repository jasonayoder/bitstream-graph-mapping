import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle

ROW = "#d9822b"   # logical E-W row through the centre (v = 0)
COL = "#2b6cb0"   # logical N-S column through the centre (u = 3)
NB = {"N": ((0, 1), "top", "in_0", "#2f855a"),
      "S": ((0, -1), "bot", "in_1", "#805ad5"),
      "E": ((1, 1), "tnr", "in_2", "#c53030"),
      "W": ((-1, -1), "bnl", "in_3", "#b7791f")}
GRP = {"N": "g0_i", "S": "g1_i", "E": "g2_i", "W": "g3_i"}
cx, cy = 3, 3

def arrow(ax, p, q, c, lw=2.5):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=18,
                 color=c, lw=lw, shrinkA=14, shrinkB=14, zorder=5))

# ---------- Diagram 1: physical tiles ----------
fig, ax = plt.subplots(figsize=(8.6, 8.6))
for x in range(7):
    for y in range(7):
        ax.add_patch(Rectangle((x - .45, y - .45), .9, .9, fc="#f4f4f4", ec="#bbbbbb", zorder=1))
        ax.text(x, y - .33, f"({x},{y})", ha="center", fontsize=7.5, color="#888", zorder=2)
# logical row v=0 (y-x=0) and column u=3 (x=3)
ax.plot([-.4, 6.4], [-.4, 6.4], color=ROW, lw=3, alpha=.55, zorder=2)
ax.plot([3, 3], [-.4, 6.4], color=COL, lw=3, alpha=.55, zorder=2)
for k in (-3, -2, -1, 1, 2, 3):   # other logical rows, faint
    xs = [max(0, -k) - .4, min(6, 6 - k) + .4]
    ax.plot(xs, [x + k for x in xs], color=ROW, lw=1, alpha=.25, ls="--", zorder=2)
ax.add_patch(Rectangle((cx - .45, cy - .45), .9, .9, fc="#ffffff", ec="black", lw=2.5, zorder=3))
ax.text(cx, cy + .05, "node", ha="center", va="center", fontsize=11, weight="bold", zorder=6)
for k, ((dx, dy), d, pin, c) in NB.items():
    x, y = cx + dx, cy + dy
    ax.add_patch(Rectangle((x - .45, y - .45), .9, .9, fc=c, alpha=.18, ec=c, lw=2, zorder=3))
    ax.text(x, y + .12, f"{k}\n{d}", ha="center", va="center", fontsize=10, weight="bold", color=c, zorder=6)
    arrow(ax, (x, y), (cx, cy), c)
ax.text(6.5, 6.75, "logical E–W row (v = y − x = 0)", color=ROW, ha="right", fontsize=10, weight="bold")
ax.text(3.08, -0.75, "logical N–S column (u = x = 3)", color=COL, ha="left", fontsize=10, weight="bold")
ax.set_xlim(-.7, 6.7); ax.set_ylim(-1, 7.05); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("1. On the chip: logic tiles (x, y), one LC layer i\n"
             "N/S are straight up/down; E/W run diagonally (tnr / bnl)", fontsize=12)
fig.text(.5, .02, "Dashed lines: other logical E–W rows. The same pattern repeats in every tile and in each of the 8 LC layers.",
         ha="center", fontsize=9, color="#555")
fig.savefig("skewed_grid_1_physical.png", dpi=200, bbox_inches="tight")

# ---------- Diagram 2: logical grid ----------
fig, ax = plt.subplots(figsize=(8.6, 8.6))
R = range(-2, 3)
for u in R:
    for v in R:
        if u < 2: ax.plot([u, u + 1], [v, v], color=ROW if v == 0 else "#cccccc", lw=3 if v == 0 else 1.2, zorder=1)
        if v < 2: ax.plot([u, u], [v, v + 1], color=COL if u == 0 else "#cccccc", lw=3 if u == 0 else 1.2, zorder=1)
for u in R:
    for v in R:
        x, y = cx + u, cy + v + u
        centre = (u, v) == (0, 0)
        ax.add_patch(Circle((u, v), .3, fc="white", ec="black", lw=2.5 if centre else 1, zorder=3))
        ax.text(u, v, f"({x},{y})", ha="center", va="center", fontsize=8.5,
                weight="bold" if centre else None, zorder=4)
for k, ((dx, dy), d, pin, c) in NB.items():
    lu, lv = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}[k]
    ax.add_patch(Circle((lu, lv), .3, fc=c, alpha=.25, ec=c, lw=2, zorder=3.5))
    arrow(ax, (lu, lv), (0, 0), c, lw=3)
    off = {"N": (.38, .55), "S": (.38, -.62), "E": (.45, .5), "W": (-.45, .5)}[k]
    ax.text(lu + off[0] - (0 if k in "NS" else 0), lv + off[1], f"{k}: {d} → {GRP[k]} → {pin}",
            ha="left" if k in "NSE" else "right", fontsize=9.5, color=c, weight="bold", zorder=6)
ax.set_xlim(-2.6, 2.6); ax.set_ylim(-2.6, 2.75); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("2. What evolution sees: a plain square grid (u, v)\n"
             "labels are the physical tile (x, y) = (u, v + u)", fontsize=12)
fig.text(.5, .04, "Every node: N→in_0, S→in_1, E→in_2, W→in_3 on tracks g0_i, g1_i, g2_i, g3_i, for every LC i.\n"
         "LUT bit k = f(N = k&1, S = k>>1&1, E = k>>2&1, W = k>>3&1), the same meaning in every node.",
         ha="center", fontsize=9.5, color="#555")
fig.savefig("skewed_grid_2_logical.png", dpi=200, bbox_inches="tight")
