#!/usr/bin/env python3
"""Data + figures for the third deck (structure: tiles, LCs, pins, tracks, nodes, edges)."""
import json
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import Rectangle              # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # repo root (deck moved to presentations/ 2026-12-11)
sys.path.insert(0, os.path.join(ROOT, "legacy"))  # legacy research code (moved 2026-12-11)
os.chdir(ROOT)
import graph_asc as G                                  # noqa: E402

FIG = os.path.join(HERE, "fig")
os.makedirs(FIG, exist_ok=True)
INK, MUTED = "#0b0b0b", "#52514e"
COL = {"lut": "#2a78d6", "dff": "#6250d6", "pin": "#1baf7a", "track": "#eda100", "clock": "#e87ba4",
       "colbuf": "#5f6368", "span": "#e34948", "none": "#ecece9"}
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})


def tint(h, a):
    h = h.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(255 - (255 - v) * a):02x}" for v in rgb)


# ------------------------------------------------------------------ bit categories
cat = [["none"] * 54 for _ in range(16)]
for e in G.DB:
    kind = e[1]
    bits = [G._pat(e)] if kind in ("buffer", "routing") else None
    for r, c, _ in G._pat(e):
        if kind.startswith("LC_"):
            bitnum = (c - 36) + 10 * (r % 2)
            cat[r][c] = "dff" if bitnum in (8, 9, 18, 19) else "lut"
        elif kind == "routing" or (kind == "buffer" and re.match(r"sp(4|12)", e[3])):
            cat[r][c] = "span"
        elif kind == "buffer" and e[3].startswith("local_g"):
            cat[r][c] = "track"
        elif kind == "buffer" and re.match(r"lutff_\d/in_", e[3]):
            cat[r][c] = "pin"
        elif kind == "buffer" and (e[3].startswith("lutff_global") or e[3].startswith("glb2local")):
            cat[r][c] = "clock"
        elif kind == "ColBufCtrl":
            cat[r][c] = "colbuf"
        elif kind == "NegClk":
            cat[r][c] = "clock"
        else:
            cat[r][c] = "span" if cat[r][c] == "none" else cat[r][c]

# F1: .asc regions with brackets
fig, ax = plt.subplots(figsize=(12.6, 4.9))
ax.set_xlim(-0.5, 58)
ax.set_ylim(16, -3.6)
ax.set_aspect("equal")
ax.axis("off")
for r in range(16):
    ax.text(-0.4, r + 0.55, f"B{r}", ha="right", va="center", fontsize=7, color=MUTED)
    for c in range(54):
        k = cat[r][c]
        ax.add_patch(Rectangle((c + 0.06, r + 0.06), 0.88, 0.88, facecolor=COL[k], edgecolor="none"))
for c in range(0, 54, 2):
    ax.text(c + 0.5, -0.25, str(c), ha="center", va="bottom", fontsize=6, color=MUTED)
for j in range(8):
    ax.text(54.5, 2 * j + 1, f"LC{j}", va="center", fontsize=8, color=MUTED)


def bracket(c0, c1, label, color, level=0):
    y = -1.25 - level * 1.15
    ax.plot([c0 + 0.1, c0 + 0.1, c1 + 0.9, c1 + 0.9], [y + 0.35, y, y, y + 0.35], color=color, lw=1.6)
    ax.text((c0 + c1 + 1) / 2, y - 0.15, label, ha="center", va="bottom", fontsize=9.5, color=color, fontweight="bold")


bracket(0, 2, "clock", "#c4507e", 1)
bracket(7, 7, "col buf", "#5f6368", 0)
bracket(14, 25, "track muxes (32 tracks x 5 bits)", "#a86f00", 0)
bracket(26, 35, "LC input-pin muxes (32 pins x 5 bits)", "#14855d", 1)
bracket(36, 43, "LUTs (8 x 16 bits)", "#2a78d6", 0)
bracket(44, 45, "DFF", "#6250d6", 1)
bracket(46, 53, "span wires (kept 0)", "#e34948", 0)
fig.savefig(os.path.join(FIG, "asc_regions.png"), dpi=220, bbox_inches="tight", pad_inches=0.04, facecolor="white")
plt.close(fig)

# F2: pin reach matrix (LC0)
tracks = [f"local_g{g}_{i}" for g in range(4) for i in range(8)]
fig, ax = plt.subplots(figsize=(12.6, 2.6))
ax.set_xlim(-2.6, 32.2)
ax.set_ylim(4.4, -1.6)
ax.axis("off")
for k in range(4):
    ax.text(-0.3, k + 0.5, f"in_{k}", ha="right", va="center", fontsize=11, color=INK, fontweight="bold")
    for ti, t in enumerate(tracks):
        ok = t in G.LCIN[(0, k)]
        ax.add_patch(Rectangle((ti + 0.08, k + 0.08), 0.84, 0.84,
                               facecolor=COL["pin"] if ok else "#f1f1ef", edgecolor="none"))
for g in range(4):
    ax.text(g * 8 + 4, -1.1, f"group {g}", ha="center", fontsize=10, color="#a86f00", fontweight="bold")
    for i in range(8):
        ax.text(g * 8 + i + 0.5, -0.3, str(i), ha="center", fontsize=8.5, color=MUTED)
fig.savefig(os.path.join(FIG, "pin_reach.png"), dpi=220, bbox_inches="tight", pad_inches=0.04, facecolor="white")
plt.close(fig)

# ------------------------------------------------------------------ neutral-variant example (story step 4)
template = G.load_template()
T1, T2 = (10, 12), (11, 12)
lut2 = lambda base: sum(1 << i for i in range(16) if (base >> (i & 3)) & 1)  # noqa: E731
graph = {"A": {"dff": True, "inputs": ["A"], "lut": sum(1 << i for i in range(16) if not i & 1)},
         "B": {"dff": True, "inputs": ["A", "B"], "lut": lut2(0b0110)},
         "C": {"dff": True, "inputs": ["A", "B"], "lut": lut2(0b1000)}}
pos = {"A": (10, 12, 0), "B": (10, 12, 1), "C": (11, 12, 0)}
routes1 = {}
ic1, _ = G.compile_graph(graph, template, pos, routes_out=routes1)
# force A onto local_g0_0 and pin in_0 in tile T2
pref = {T2: {"track": {(-1, 0, 0): "local_g0_0", (-1, 0, 1): routes1[T2]["track"][(-1, 0, 1)]},
             "pin": {"C": {"A": 0, "B": routes1[T2]["pin"]["C"]["B"]}}}}
routes2 = {}
ic2, _ = G.compile_graph(graph, template, pos, prefer=pref, routes_out=routes2)
diff = [(r, c, ic1.logic_tiles[T2][r][c], ic2.logic_tiles[T2][r][c]) for r in range(16) for c in range(54)
        if ic1.logic_tiles[T2][r][c] != ic2.logic_tiles[T2][r][c]]
for ic in (ic1, ic2):
    assert G.canon(G.decompile(ic, [T1, T2])) is not None
same_graph = G.canon(G.decompile(ic1, [T1, T2])) != G.canon(G.decompile(ic2, [T1, T2]))
p1 = os.path.join(G.BUILD, "neutral_a.asc")
p2 = os.path.join(G.BUILD, "neutral_b.asc")
ic1.write_file(p1)
ic2.write_file(p2)
m1, _, _ = G.simulate_compare(graph, pos, p1, "neutral_a")
m2, _, _ = G.simulate_compare(graph, pos, p2, "neutral_b")


def lutval(ic, lc):
    t = ic.logic_tiles[T2]
    return sum((t[r][c] == "1") << k for k, (r, c) in enumerate(G.lut_pos(lc, k) for k in range(16)))


variant = {
    "a": {"track": routes1[T2]["track"][(-1, 0, 0)], "pin": routes1[T2]["pin"]["C"]["A"], "lut": f"0x{lutval(ic1, 0):04X}"},
    "b": {"track": routes2[T2]["track"][(-1, 0, 0)], "pin": routes2[T2]["pin"]["C"]["A"], "lut": f"0x{lutval(ic2, 0):04X}"},
    "bits_changed": len(diff), "diff": diff, "sim_mismatch": [m1, m2],
    "phys_differs": same_graph,
}
print("neutral variant:", variant["a"], "->", variant["b"], "bits changed", len(diff), "sim", m1, m2)

data = {
    "variant": variant,
    "track_bits": {t: sorted(G.MUX_BITS[t]) for t in ["local_g0_0", "local_g1_0"]},
    "pin_bits": {p: sorted(G.MUX_BITS[p]) for p in ["lutff_0/in_0", "lutff_0/in_3"]},
    "pin_extra_in3": [t for t in tracks if t not in G.LCIN[(0, 3)] and t not in G.LCIN[(0, 1)]],
    "rejections": {"tiles": 120, "tried": 3190, "kept": 2881, "track_capacity": 308, "pin_reach": 1, "search_limit": 0},
    "fabric": {"normal": {"edges": 13156, "cross": 7665, "tracks": "9-27", "time": "3 min", "kept": "97%"},
               "max": {"edges": 21120, "cross": 14635, "tracks": "18-30", "time": "14 min", "kept": "91%"}},
}
json.dump(data, open(os.path.join(HERE, "deck3.json"), "w"), indent=1)
print("wrote deck3.json + figures")
