import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, FancyBboxPatch

COL = {"N": "#2f855a", "S": "#805ad5", "E": "#c53030", "W": "#b7791f", "F": "#2b6cb0"}
LC = {"F": 1, "N": 3, "S": 5, "E": 7, "W": 0}
PIN = {"N": 0, "S": 1, "E": 2, "W": 3}

def box(ax, x, y, w, h, fc, ec, txt, fs=9, color="black", bold=True, z=3):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02", fc=fc, ec=ec, lw=1.6, zorder=z))
    ax.text(x, y, txt, ha="center", va="center", fontsize=fs, color=color, weight="bold" if bold else None, zorder=z + 1)

def arr(ax, p, q, c, lw=1.6, ls="-", rad=0.0, z=5, ms=11):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=c, lw=lw, linestyle=ls,
                 shrinkA=2, shrinkB=2, connectionstyle=f"arc3,rad={rad}", zorder=z))

fig, (ax, bx) = plt.subplots(1, 2, figsize=(17, 8.6), gridspec_kw={"width_ratios": [1.15, 1]})

# ---------------- panel A: one cell and the facing outputs of its neighbours
R = 3.2
ax.add_patch(Rectangle((-R, -R), 2 * R, 2 * R, fc="#fafafa", ec="black", lw=2.4, zorder=1))
ax.text(-R + .1, R - .12, "tile (x, y) = one Thompson cell", fontsize=9.5, weight="bold", va="top")
ax.text(R - .1, -R + .1, "LC2, LC4, LC6 free", ha="right", va="bottom", fontsize=8.5, color="#888")
pos = {"F": (0, 0), "N": (0, 1.95), "S": (0, -1.95), "E": (1.95, 0), "W": (-1.95, 0)}
SRCS = {"F": ["N", "S", "E", "W"]}
for X in "NSEW":
    SRCS[X] = [("F" if d == X else d) for d in "NSEW"]      # pin k reads direction k, F on its own pin
for k, (x, y) in pos.items():
    lab = "F" if k == "F" else f"{k}-out"
    box(ax, x, y + .2, 1.5, .78, "white", COL[k], f"{lab}\nLC{LC[k]}", fs=8.5, color=COL[k])
    for p, src in enumerate(SRCS[k]):
        px = x - .54 + p * .36
        ax.add_patch(Rectangle((px - .15, y - .45), .3, .26, fc=COL[src], ec="white", lw=.8, zorder=6))
        ax.text(px, y - .32, str(p), ha="center", va="center", fontsize=6.5, color="white", weight="bold", zorder=7)
ax.text(0, -R - .35, "coloured squares under each box = its pins in_0..in_3, coloured by the signal they read",
        ha="center", fontsize=8.5, color="#444", va="top")
D = 7.0
names = {"N": "north", "S": "south", "E": "east", "W": "west"}
off = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
for d, (dx, dy) in off.items():
    cx, cy = dx * D, dy * D
    ax.add_patch(Rectangle((cx - 1.7, cy - 1.7), 3.4, 3.4, fc="#f3f3f3", ec="#aaa", ls="--", lw=1.2, zorder=1))
    ax.text(cx, cy + (1.45 if dy >= 0 else -1.6), f"{names[d]} neighbour", ha="center", fontsize=8.5, color="#666")
    o = {"N": "S", "S": "N", "E": "W", "W": "E"}[d]
    fx, fy = cx - dx * 0.9, cy - dy * 0.9
    box(ax, fx, fy, 2.3, .6, "white", COL[d], f"its {o}-out (LC{LC[o]})", fs=7.8, color=COL[d])
    # incoming bus: neighbour's facing output -> edge of our tile
    sx, sy = fx - dx * .8 + (-.35 if dy else 0), fy - dy * .4 + (-.35 if dx else 0)
    ex, ey = dx * R + (-.35 if dy else 0), dy * R + (-.35 if dx else 0)
    arr(ax, (sx, sy), (ex, ey), COL[d], lw=2.6, ms=14)
    ax.text((sx + ex) / 2 + (-.2 if dy else 0), (sy + ey) / 2 + (0 if dy else -.3), f"{d}-in",
            fontsize=8.5, color=COL[d], weight="bold", ha="right" if dy else "center")
    # our output toward that neighbour
    ox, oy = pos[d]
    ps = (ox + dx * .78 + (.35 if dy else 0), oy + dy * .5 + (.35 if dx else 0) + .1)
    pe = (dx * (D - 1.75) + (.35 if dy else 0), dy * (D - 1.75) + (.35 if dx else 0) + (.1 if dx else 0))
    arr(ax, ps, pe, COL[d], lw=2.2, ls=(0, (4, 2)), ms=13)
for k in "NSEW":
    x, y = pos[k]
    arr(ax, (0, .12), (x * .62, .12 + (y * .62 if y else 0)), COL["F"], lw=1.3, ms=9)
ax.set_xlim(-9, 9); ax.set_ylim(-9.2, 9); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("One Thompson cell = 5 logic cells in one tile\n"
             "solid: a neighbour's facing output arriving (read by F and the 3 other outputs); "
             "dashed: this cell's outputs leaving", fontsize=10.5)

# ---------------- panel B: pass-through example
bx.set_xlim(0, 10); bx.set_ylim(0, 8.6); bx.axis("off")
bx.set_title("Routing through a cell, as in Thompson's chip", fontsize=11)
cells = {"A": 1.6, "B": 5.0, "C": 8.4}
for n, x in cells.items():
    bx.add_patch(Rectangle((x - 1.3, 4.0), 2.6, 2.6, fc="#fafafa", ec="black", lw=1.8))
    bx.text(x, 6.75, f"cell {n}", ha="center", fontsize=10, weight="bold")
    for k, (dx, dy) in {"F": (0, 0), "N": (0, .8), "S": (0, -.8), "E": (.85, 0), "W": (-.85, 0)}.items():
        on = (n == "A" and k == "E") or (n == "B" and k in ("E", "F", "N")) or (n == "C" and k == "F")
        box(bx, x + dx, 5.3 + dy, .62, .42, "white" if not on else COL[k] + "33", COL[k] if on else "#bbb",
            k if k == "F" else k + "o", fs=7.5, color=COL[k] if on else "#999", bold=on)
# path A.E-out -> B.E-out (selects W) -> C
arr(bx, (cells["A"] + 1.16, 5.3), (cells["B"] - 1.16, 5.3), COL["W"], lw=2.6, ms=14)
bx.add_patch(FancyArrowPatch((cells["B"] - 1.16, 5.3), (cells["B"] + .54, 5.3), arrowstyle="-|>", mutation_scale=12,
             color=COL["W"], lw=2.2, connectionstyle="arc3,rad=-0.55", zorder=6))
arr(bx, (cells["B"] + 1.16, 5.3), (cells["C"] - 1.16, 5.3), COL["W"], lw=2.6, ms=14)
# B's F computes and drives north
arr(bx, (cells["B"], 5.52), (cells["B"], 5.9), COL["F"], lw=1.8)
arr(bx, (cells["B"], 6.3), (cells["B"], 7.4), COL["N"], lw=2.4, ls=(0, (4, 2)))
bx.text(cells["B"] + .15, 7.6, "B's N-out = F", color=COL["N"], fontsize=9, weight="bold")
bx.text(cells["B"], 3.55, "B's E-out selects W:\nA's signal passes straight through to C\nwhile B's F computes something else",
        ha="center", va="top", fontsize=9.5, color="#333")
bx.text(0.2, 1.9,
        "An output LC is a 4-input LUT over (F + the 3 other sides).\n"
        "Thompson-style: its truth table is just a selector (pick F, N, S, E or W,\n"
        "optionally inverted): about 2–3 genome bits per output.\n"
        "Extended: evolve all 16 bits, so outputs can compute too.\n\n"
        "Pins are fixed: N→in_0, S→in_1, E→in_2, W→in_3; an output LC puts F\n"
        "on the pin of its own direction (it never reads the side it drives).",
        fontsize=9.2, va="top", color="#333")
fig.savefig("thompson_cell.png", dpi=160, bbox_inches="tight")
