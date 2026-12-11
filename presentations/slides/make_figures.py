#!/usr/bin/env python3
"""Render the .asc bit-map figures used in the slide deck (reads ../../build/anatomy.json)."""
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.patches import Rectangle             # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "..", "..", "build", "anatomy.json")))  # repo-root build/ (moved 2026-12-11)
FIG = os.path.join(HERE, "fig")
os.makedirs(FIG, exist_ok=True)

INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#ffffff"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})

# one colour per bit function, used identically in every figure and on the slides
CAT = {
    "lut":     ("#2a78d6", "LUT truth table"),
    "lccfg":   ("#6250d6", "LC config (carry, DFF, set/reset)"),
    "lcin":    ("#1baf7a", "LC input mux"),
    "cascade": ("#008300", "LUT cascade enable"),
    "track":   ("#eda100", "Local track mux"),
    "global":  ("#e87ba4", "Clock / enable / set-reset select"),
    "spandrv": ("#eb6834", "Output -> span wire driver"),
    "routing": ("#e34948", "Span-to-span switch"),
    "other":   ("#5f6368", "Column buffer + carry-in"),
    "unused":  ("#e9e9e6", "No function"),
}
grid = [row[:] for row in A["grid"]]
for name, dst, bits in A["cascade"]:
    m = re.match(r"B(\d+)\[(\d+)\]", bits[0])
    grid[int(m.group(1))][int(m.group(2))] = "cascade"
for r in range(16):
    for c in range(54):
        if grid[r][c] in ("colbuf", "carry"):
            grid[r][c] = "other"
json.dump({k: v[0] for k, v in CAT.items()}, open(os.path.join(FIG, "colors.json"), "w"))
json.dump({k: sum(row.count(k) for row in grid) for k in CAT},
          open(os.path.join(FIG, "counts.json"), "w"))


def tint(hexc, a):
    h = hexc.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(255 - (255 - v) * a):02x}" for v in rgb)


def tile_axes(ax, rows=16, cols=54, lc_labels=True):
    ax.set_xlim(0, cols)
    ax.set_ylim(rows, 0)
    ax.set_aspect("equal")
    ax.set_xticks([c + 0.5 for c in range(0, cols, 2)])
    ax.set_xticklabels([str(c) for c in range(0, cols, 2)], fontsize=6.5)
    ax.set_yticks([r + 0.5 for r in range(rows)])
    ax.set_yticklabels([f"B{r}" for r in range(rows)], fontsize=7)
    ax.tick_params(length=0, pad=2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.xaxis.tick_top()
    if lc_labels:
        for i in range(8):
            ax.text(cols + 0.6, 2 * i + 1, f"LC{i}", va="center", fontsize=7.5, color=MUTED)


def draw_cells(ax, colour_of, edge_of=None, lw=0.9):
    for r in range(16):
        for c in range(54):
            fc = colour_of(r, c)
            ax.add_patch(Rectangle((c + 0.06, r + 0.06), 0.88, 0.88, facecolor=fc,
                                   edgecolor=(edge_of(r, c) if edge_of else "none"),
                                   linewidth=lw))


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), dpi=220, bbox_inches="tight", pad_inches=0.04,
                facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- F1 anatomy
fig, ax = plt.subplots(figsize=(12.4, 4.0))
tile_axes(ax)
draw_cells(ax, lambda r, c: CAT[grid[r][c]][0])
save(fig, "anatomy.png")

# ---------------------------------------------------------------- F2 seed tile overlay
seed = A["seed_tile"]
fig, ax = plt.subplots(figsize=(12.4, 4.0))
tile_axes(ax)
draw_cells(ax,
           lambda r, c: CAT[grid[r][c]][0] if seed[r][c] == "1" else tint(CAT[grid[r][c]][0], 0.16),
           lambda r, c: INK if seed[r][c] == "1" else "none", lw=0.9)
for r in range(16):
    for c in range(54):
        if seed[r][c] == "1":
            ax.text(c + 0.5, r + 0.55, "1", ha="center", va="center", fontsize=5.5,
                    color="white", fontweight="bold")
save(fig, "seed_overlay.png")

# ---------------------------------------------------------------- F3 genome mask
MASK = {
    "raw":   ("#2a78d6", "Evolve as raw bits"),
    "gene":  ("#1baf7a", "Evolve as one-of-N mux gene"),
    "tmpl":  ("#8a8a86", "Copy from template tile"),
    "zero":  ("#e34948", "Force to 0"),
    "none":  ("#e9e9e6", "No function (leave 0)"),
}
mask_of = {"lut": "raw", "lccfg": "raw", "lcin": "gene", "cascade": "gene", "track": "gene",
           "global": "tmpl", "other": "tmpl", "spandrv": "zero", "routing": "zero",
           "unused": "none"}
# carry-in bits are forced to 0 (keeps the tile independent of the tile below);
# ColBufCtrl bits come from the template
for r in range(16):
    for c in range(54):
        if A["grid"][r][c] == "carry":
            grid[r][c] = "carry_zero"
mask_of["carry_zero"] = "zero"
json.dump({k: v[0] for k, v in MASK.items()}, open(os.path.join(FIG, "mask_colors.json"), "w"))
json.dump({m: sum(1 for row in grid for v in row if mask_of[v] == m) for m in MASK},
          open(os.path.join(FIG, "mask_counts.json"), "w"))
fig, ax = plt.subplots(figsize=(12.4, 4.0))
tile_axes(ax)
draw_cells(ax, lambda r, c: MASK[mask_of[grid[r][c]]][0])
save(fig, "genome_mask.png")

# ---------------------------------------------------------------- F4 floorplan
fp = A["floorplan"]
TT = {"LOGIC": "#2a78d6", "RAMB": "#eb6834", "RAMT": "#eb6834", "IO": "#1baf7a",
      "DSP0": "#6250d6", "DSP1": "#6250d6", "DSP2": "#6250d6", "DSP3": "#6250d6",
      "IPCON": "#e87ba4", "none": "#ffffff"}
colbuf = {tuple(map(int, k.split(","))) for k in A["colbuf_tiles"]}
fig, ax = plt.subplots(figsize=(5.2, 6.2))
for k, t in fp.items():
    x, y = map(int, k.split(","))
    c = TT[t]
    if t == "LOGIC":
        c = tint(c, 0.55)
    ax.add_patch(Rectangle((x + 0.06, y + 0.06), 0.88, 0.88, facecolor=c, edgecolor="none"))
    if (x, y) in colbuf and t == "LOGIC":
        ax.add_patch(Rectangle((x + 0.3, y + 0.3), 0.4, 0.4, facecolor=INK, edgecolor="none"))
ax.add_patch(Rectangle((5.02, 30.02), 0.96, 0.96, facecolor="none", edgecolor="#e34948", linewidth=2.2))
ax.set_xlim(0, 26)
ax.set_ylim(0, 32)
ax.set_aspect("equal")
ax.set_xticks([x + 0.5 for x in range(0, 26, 5)])
ax.set_xticklabels([str(x) for x in range(0, 26, 5)])
ax.set_yticks([y + 0.5 for y in range(0, 32, 5)])
ax.set_yticklabels([str(y) for y in range(0, 32, 5)])
ax.tick_params(length=0)
ax.set_xlabel("tile x")
ax.set_ylabel("tile y")
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "floorplan.png")
json.dump(TT, open(os.path.join(FIG, "floorplan_colors.json"), "w"))

# ---------------------------------------------------------------- F5 track mux patterns
ex = A["track_example"]
bits = [f"B{r}[{c}]" for r, c in ex["bits"]]
bitlabels = [f"B{r}\n[{c}]" for r, c in ex["bits"]]
# rebuild patterns from the icebox db
import sys                                            # noqa: E402
sys.path.insert(0, "/usr/local/bin")
import icebox                                         # noqa: E402
ents = [e for e in icebox.logictile_5k_db if e[1] == "buffer" and e[3] == ex["dst"]]
ents.sort(key=lambda e: (not (e[2].startswith("lutff") or e[2].startswith("neigh")), e[2]))
fig, ax = plt.subplots(figsize=(5.0, 6.4))
n = len(ents)
for i, e in enumerate(ents):
    local = e[2].startswith("lutff") or e[2].startswith("neigh")
    col = "#1baf7a" if local else "#eb6834"
    pat = {re.sub("!", "", b): ("0" if b.startswith("!") else "1") for b in e[0]}
    for j, b in enumerate(bits):
        v = pat[b]
        ax.add_patch(Rectangle((j + 0.06, i + 0.06), 0.88, 0.88,
                               facecolor=(col if v == "1" else tint(col, 0.14)), edgecolor="none"))
        ax.text(j + 0.5, i + 0.52, v, ha="center", va="center", fontsize=11,
                color=("white" if v == "1" else MUTED), fontweight="bold")
    ax.text(len(bits) + 0.3, i + 0.52, e[2], va="center", fontsize=13, color=INK)
ax.set_xlim(0, len(bits) + 5.4)
ax.set_ylim(n, 0)
ax.set_aspect("equal")
ax.set_xticks([j + 0.5 for j in range(len(bits))])
ax.set_xticklabels(bitlabels, rotation=0, fontsize=10)
ax.xaxis.tick_top()
ax.set_yticks([])
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "track_mux.png")

print("figures written to", FIG)
