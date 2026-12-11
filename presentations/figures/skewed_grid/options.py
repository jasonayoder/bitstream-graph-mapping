import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

C = {"N": "#2f855a", "S": "#805ad5", "E": "#c53030", "W": "#b7791f"}
NODE, RELAY, OTHER, IDLE = "#2b6cb0", "#dd6b20", "#a3bffa", "#ececec"
TW, TH = 1.0, 1.25          # tile pitch

def slot_xy(x, y, k):       # centre of LC k slot in tile (x, y); LC0 at top
    return x * TW * 1.25 + .5, y * TH * 1.2 + 1.08 - k * .13

def draw_tiles(ax, kind):
    for x in range(4):
        for y in range(3):
            X0, Y0 = x * TW * 1.25, y * TH * 1.2
            ax.add_patch(Rectangle((X0, Y0), TW, TH, fc="#fafafa", ec="#999", lw=1.2, zorder=1))
            ax.text(X0 + .5, Y0 - .1, f"tile ({x},{y})", ha="center", va="top", fontsize=7.5, color="#777")
            for k in range(8):
                fc, lab = kind(x, y, k)
                sx, sy = slot_xy(x, y, k)
                ax.add_patch(Rectangle((sx - .4, sy - .055), .8, .11, fc=fc, ec="#bbb", lw=.5, zorder=2))
                if lab:
                    ax.text(sx, sy, lab, ha="center", va="center", fontsize=6.3, zorder=3,
                            color="white" if fc in (NODE, RELAY) else "#333")

def arrow(ax, p, q, c, lw=2.2, ls="-", rad=0.0, z=6):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, color=c, lw=lw, linestyle=ls,
                 shrinkA=3, shrinkB=3, connectionstyle=f"arc3,rad={rad}", zorder=z))

def table(ax, title, rows, notes):
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.text(0, .97, title, fontsize=11, weight="bold", va="top")
    y = .87
    ax.text(0, y, "input", fontsize=9, weight="bold"); ax.text(.13, y, "comes from", fontsize=9, weight="bold")
    ax.text(.5, y, "track", fontsize=9, weight="bold"); ax.text(.72, y, "LUT pin", fontsize=9, weight="bold")
    for k, src, trk, pin in rows:
        y -= .065
        ax.text(0, y, k, fontsize=9.5, weight="bold", color=C.get(k, RELAY))
        ax.text(.13, y, src, fontsize=9); ax.text(.5, y, trk, fontsize=9, family="monospace"); ax.text(.72, y, pin, fontsize=9, family="monospace")
    y -= .1
    for n in notes:
        ax.text(0, y, n, fontsize=9.2, va="top", wrap=True); y -= .075 * (1 + n.count("\n"))

def legend(ax, items):
    for i, (fc, lab) in enumerate(items):
        ax.add_patch(Rectangle((.05 + i * 1.45, -.75), .3, .14, fc=fc, ec="#999", zorder=2))
        ax.text(.4 + i * 1.45, -.68, lab, fontsize=8, va="center")

def finish(fig, ax, title, path):
    ax.set_xlim(-.2, 4 * 1.25 * TW); ax.set_ylim(-.9, 3 * TH * 1.2 + .1); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=11.5)
    fig.savefig(path, dpi=200, bbox_inches="tight"); plt.close(fig)

CX, CY = 2, 1   # the highlighted node's tile

# ---------------- Option 1: alternate LC index by column ----------------
def k1(x, y, k):
    mine = 0 if x % 2 == 0 else 1
    if k == mine: return NODE, f"LC{k} grid A"
    if k % 2 == (x % 2): return OTHER, f"LC{k} grid {'ABCD'[k//2]}"
    return IDLE, f"LC{k} free"
fig, (ax, at) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw={"width_ratios": [1.15, 1]})
draw_tiles(ax, k1)
for x in range(4):            # faint grid-A links
    for y in range(3):
        a = slot_xy(x, y, x % 2)
        if x < 3: ax.plot([a[0] + .4, slot_xy(x + 1, y, (x + 1) % 2)[0] - .4], [a[1], slot_xy(x + 1, y, (x + 1) % 2)[1]], color=NODE, lw=1, alpha=.35, zorder=4)
        if y < 2: ax.plot([a[0], a[0]], [a[1] + .06, slot_xy(x, y + 1, x % 2)[1] - .06], color=NODE, lw=1, alpha=.35, zorder=4)
d = slot_xy(CX, CY, 0)
arrow(ax, slot_xy(CX, CY + 1, 0), d, C["N"], rad=.35); arrow(ax, slot_xy(CX, CY - 1, 0), d, C["S"], rad=-.35)
arrow(ax, slot_xy(CX + 1, CY, 1), d, C["E"]); arrow(ax, slot_xy(CX - 1, CY, 1), d, C["W"])
legend(ax, [(NODE, "grid A node"), (OTHER, "grids B–D nodes"), (IDLE, "free LC")])
table(at, "Inputs of the grid-A node in tile (2,1), LC0",
      [("N", "top, LC0", "local_g0_0", "in_0"), ("S", "bot, LC0", "local_g1_0", "in_1"),
       ("W", "lft, LC1", "local_g1_1", "in_2"), ("E", "rgt, LC1", "local_g2_1", "in_3")],
      ["Even columns put the node at LC i, odd columns at LC i+1, so W arrives on",
       "index i+1's tracks and no longer competes with N/S on index i.",
       "Pins are the same in every node: N→in_0, S→in_1, W→in_2, E→in_3.",
       "Density: 4 grids (LC pairs 0/1, 2/3, 4/5, 6/7) → 4 nodes per tile,\n4 LCs per tile left free. Plain square layout, direct wires only.",
       "Checked against the chip tables for all 4 grids at once."])
finish(fig, ax, "Option 1: alternate the LC index by column (true square grid, half density)",
       "option1_alternating_lc.png")

# ---------------- Option 2: relay LC ----------------
def k2(x, y, k):
    if k % 2 == 0: return (NODE if k == 0 else OTHER), f"LC{k} node"
    return (RELAY if k == 1 else "#fbd38d"), f"LC{k} relay of LC{k-1}"
fig, (ax, at) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw={"width_ratios": [1.15, 1]})
draw_tiles(ax, k2)
for x in range(4):
    for y in range(3):
        a, r = slot_xy(x, y, 0), slot_xy(x, y, 1)
        arrow(ax, (a[0] + .4, a[1]), (r[0] + .4, r[1]), RELAY, lw=1, rad=-1.2, z=5)
d = slot_xy(CX, CY, 0)
arrow(ax, slot_xy(CX, CY + 1, 0), d, C["N"], rad=.35); arrow(ax, slot_xy(CX, CY - 1, 0), d, C["S"], rad=-.35)
arrow(ax, slot_xy(CX + 1, CY, 0), d, C["E"])
arrow(ax, slot_xy(CX - 1, CY, 1), d, C["W"], rad=.1)
legend(ax, [(NODE, "node, layer 0"), (RELAY, "relay (buffer)"), (OTHER, "nodes, layers 2/4/6")])
table(at, "Inputs of the node in tile (2,1), LC0",
      [("N", "top, LC0", "local_g0_0", "in_0"), ("S", "bot, LC0", "local_g1_0", "in_1"),
       ("W", "lft, LC1 (relay)", "local_g1_1", "in_2"), ("E", "rgt, LC0", "local_g3_0", "in_3"),
       ("relay", "own tile, LC0", "local_g2_0", "LC1 in_1")],
      ["Every tile copies its node (LC0) into a relay LC (LC1). The east neighbour",
       "reads the relay instead of the node, so W arrives as an LC1 signal on",
       "index 1's tracks. Same pins in every node: N→in_0, S→in_1, W→in_2, E→in_3.",
       "Density: 4 grids → 4 nodes + 4 relays per tile (all 8 LCs busy).\nSame node count as option 1, but every tile is identical.",
       "Cost: W passes through one extra LUT, so it is slower than N/S/E\n(matters clockless). The relay could also be an evolvable hidden node.",
       "Checked against the chip tables for all 4 grids at once."])
finish(fig, ax, "Option 2: relay W through a second LC (true square grid, half density)",
       "option2_relay_lc.png")

# ---------------- Option 3: span wire for W ----------------
def k3(x, y, k):
    if k == 0: return NODE, "LC0 node"
    if k in (2, 4, 6): return OTHER, f"LC{k} node"
    return IDLE, f"LC{k} free"
fig, (ax, at) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw={"width_ratios": [1.15, 1]})
draw_tiles(ax, k3)
d = slot_xy(CX, CY, 0)
arrow(ax, slot_xy(CX, CY + 1, 0), d, C["N"], rad=.35); arrow(ax, slot_xy(CX, CY - 1, 0), d, C["S"], rad=-.35)
arrow(ax, slot_xy(CX + 1, CY, 0), d, C["E"])
s = slot_xy(CX - 1, CY, 0); yspan = CY * TH * 1.2 - .02
ax.plot([s[0], s[0]], [s[1] - .06, yspan], color=C["W"], lw=2.2, zorder=6)
ax.plot([s[0], d[0] - .25], [yspan, yspan], color=C["W"], lw=4, zorder=6)
ax.plot([d[0] - .25, 4 * 1.25 * TW - .1], [yspan, yspan], color=C["W"], lw=4, alpha=.3, ls=(0, (3, 2)), zorder=6)
arrow(ax, (d[0] - .25, yspan), (d[0] - .3, d[1] - .06), C["W"])
ax.text(.05, -.4, "thick brown line = W input on a horizontal span wire (sp4_h, ~4 tiles long; faded part = rest of the wire)", fontsize=8, color=C["W"], weight="bold")
legend(ax, [(NODE, "node, layer 0"), (OTHER, "nodes, layers 2/4/6"), (IDLE, "free LC")])
table(at, "Inputs of the node in tile (2,1), LC0",
      [("N", "top, LC0", "local_g0_0", "in_0"), ("S", "bot, LC0", "local_g1_0", "in_3"),
       ("E", "rgt, LC0", "local_g2_0", "in_2"),
       ("W", "lft LC0 → sp4_h_r_0\n(called sp4_h_r_13 here)", "local_g0_5", "in_1")],
      ["", "The W neighbour drives its output onto a horizontal span wire, and the",
       "node's tile picks it up on a spare track of another index (g0_5 here).",
       "Pins are the same in every node: N→in_0, W→in_1, E→in_2, S→in_3.",
       "Density: 4 grids (layers 0, 2, 4, 6). All 8 layers did not fit with\n4-tile spans; 12-tile spans not tried.",
       "Cost: extra span-driver bits per edge; a span is a shared wire that\noccupies ~4 tiles (needs contention checks); W is slower than N/S/E;\nspans break at the RAM columns. Leaves 'local routing only'.",
       "Checked against the chip tables (one row, all 4 grids, periodic)."])
finish(fig, ax, "Option 3: carry W on a span wire (true square grid, half density)",
       "option3_span_wire.png")
