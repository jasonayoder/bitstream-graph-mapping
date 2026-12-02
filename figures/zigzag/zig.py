import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle

G01, G23 = "#2b6cb0", "#dd6b20"
ROWC = ["#e6f0ff", "#eaf7ea", "#fdf0e6"]          # row types 0,1,2 backgrounds
SHIFT = {0: 0, 1: 0, 2: -1}
NSTEP = {0: ("top", (0, 1)), 1: ("tnl", (-1, 1)), 2: ("tnr", (1, 1))}
GROUP = {"top": G01, "bot": G01, "lft": G01, "bnr": G01, "rgt": G23, "tnl": G23, "tnr": G23, "bnl": G23}
NCOL, NROW, M = 9, 6, 8                             # physical cols, rows, logical columns

def pos(u, y): return u + 1 + SHIFT[y % 3], y

def arrow(ax, p, q, c, lw=2.2, z=6, ms=13):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=c, lw=lw,
                 shrinkA=9, shrinkB=9, zorder=z))

fig = plt.figure(figsize=(16, 9.2))
ax = fig.add_axes([0.02, 0.06, 0.55, 0.84])
# tiles
for x in range(NCOL):
    for y in range(NROW):
        ax.add_patch(Rectangle((x - .46, y - .46), .92, .92, fc=ROWC[y % 3], ec="#bbb", lw=1, zorder=1))
        ax.text(x + .4, y - .4, f"({x},{y})", fontsize=6.5, color="#999", ha="right", va="bottom", zorder=2)
for y in range(NROW):
    ax.text(-.75, y, f"row type {y % 3}\nN step = {NSTEP[y % 3][0]}", ha="right", va="center", fontsize=8.5)
# logical rows (horizontal) and columns (zigzag)
for y in range(NROW):
    a, b = pos(0, y), pos(M - 1, y)
    ax.plot([a[0], b[0]], [y, y], color="#888", lw=1.3, zorder=3)
for u in range(M):
    pts = [pos(u, y) for y in range(NROW)]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#888", lw=1.3, zorder=3)
for u in range(M):
    for y in range(NROW):
        x, _ = pos(u, y)
        ax.add_patch(Circle((x, y), .2, fc="white", ec="#444", lw=1, zorder=4))
        ax.text(x, y, f"{u},{y}", ha="center", va="center", fontsize=6, zorder=5)
# highlight one logical column
hu = 3
pts = [pos(hu, y) for y in range(NROW)]
ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#c53030", lw=3.5, alpha=.6, zorder=3.5)
ax.text(pts[-1][0], NROW - .35, f"logical column u={hu}", color="#c53030", ha="center", fontsize=9, weight="bold")
ax.annotate("", xy=(0, -.75), xytext=(0, -.75))
ax.text(0, -.85, "col x=0 used only\nby type-2 rows", ha="center", va="top", fontsize=8, color="#555")
ax.text(NCOL - 1, -.85, f"col x={NCOL-1} not used\nby type-2 rows", ha="center", va="top", fontsize=8, color="#555")
ax.set_xlim(-2.4, NCOL - .3); ax.set_ylim(-1.6, NROW + .1); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("On the chip: a zigzag grid (one LC layer; all 8 layers identical)\n"
             "logical rows stay horizontal; logical columns wiggle one tile left and back every 3 rows",
             fontsize=11.5)

# right: one node per row type with its 4 inputs
S_OF = {t: NSTEP[(t - 1) % 3] for t in range(3)}   # S comes from the row below's N step, reversed
INV = {"top": "bot", "tnl": "bnr", "tnr": "bnl"}
for k, t in enumerate((2, 1, 0)):
    a = fig.add_axes([0.60, 0.04 + k * 0.285, 0.22, 0.25])
    for x in range(3):
        for y in range(3):
            a.add_patch(Rectangle((x - .45, y - .45), .9, .9, fc=ROWC[(t - 1 + y) % 3], ec="#bbb", zorder=1))
    a.add_patch(Rectangle((.55, .55), .9, .9, fc="white", ec="black", lw=2.2, zorder=2))
    a.text(1, 1, "node\nLC i", ha="center", va="center", fontsize=8.5, weight="bold", zorder=7)
    nname, nd = NSTEP[t]
    sname = INV[S_OF[t][0]]; sd = (-S_OF[t][1][0], -S_OF[t][1][1])
    ins = [("N", nname, nd, "in_0"), ("S", sname, sd, "in_2"), ("E", "rgt", (1, 0), "in_1"), ("W", "lft", (-1, 0), "in_3")]
    for lab, d, (dx, dy), pin in ins:
        c = GROUP[d]
        a.add_patch(Rectangle((1 + dx - .45, 1 + dy - .45), .9, .9, fc=c, alpha=.22, ec=c, lw=1.8, zorder=3))
        a.text(1 + dx, 1 + dy, f"{lab}\n{d}\n→{pin}", ha="center", va="center", fontsize=7.5, color=c, weight="bold", zorder=7)
        arrow(a, (1 + dx, 1 + dy), (1, 1), c, lw=1.8, ms=10)
    a.set_xlim(-.6, 2.6); a.set_ylim(-.6, 2.6); a.set_aspect("equal"); a.axis("off")
    a.set_title(f"node in a row of type {t}", fontsize=10)
    a.text(2.75, 1.6, f"groups 0/1 (blue): {sum(GROUP[i[1]]==G01 for i in ins)}\ngroups 2/3 (orange): {sum(GROUP[i[1]]==G23 for i in ins)}",
           fontsize=8.5, va="center")
fig.text(0.60, 0.975, "Why it fits: every node takes 2 inputs from the blue groups and 2 from the orange groups",
         fontsize=10.5, weight="bold")
fig.text(0.60, 0.952, "(each direction reaches only 2 of the 4 tracks for LC i, exactly as in the square-grid diagram)",
         fontsize=9, color="#555")
fig.text(0.02, 0.015,
         "Pins are fixed in every node: N→in_0, E→in_1, S→in_2, W→in_3.  Footprint is a rectangle one column wider than the "
         "logical width: centre island 11 × 30, full fabric 19 × 30 (8 layers).",
         fontsize=9.5, color="#333")
fig.savefig("zigzag_grid.png", dpi=170, bbox_inches="tight")
