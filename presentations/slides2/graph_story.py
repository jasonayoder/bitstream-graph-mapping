#!/usr/bin/env python3
"""
Build a step-by-step graph story with graph_asc, verify each step, and export
everything the deck needs: tile bits, per-bit annotations, subset values,
bit-dictionary tables, and figures.

Writes slides2/story.json and slides2/fig/*.png
"""
import copy
import json
import os
import re
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle, Circle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # repo root (deck moved to presentations/ 2026-12-11)
sys.path.insert(0, os.path.join(ROOT, "legacy"))  # legacy research code (moved 2026-12-11)
os.chdir(ROOT)
import graph_asc as G                                             # noqa: E402
import icebox                                                     # noqa: E402

FIG = os.path.join(HERE, "fig")
os.makedirs(FIG, exist_ok=True)
T1, T2 = (10, 12), (11, 12)

# colours shared with the first deck
COL = {"lut": "#2a78d6", "dff": "#6250d6", "lcin": "#1baf7a", "track": "#eda100",
       "clock": "#e87ba4", "none": "#e9e9e6"}
TEXT_COL = {"lut": "#2a78d6", "dff": "#6250d6", "lcin": "#14855d", "track": "#a86f00",
            "clock": "#c4507e"}
INK, MUTED = "#0b0b0b", "#52514e"


def lut_from(base, k):
    """Expand a truth table over k logical inputs to 16 bits (ignores unused inputs)."""
    t = 0
    for idx in range(16):
        if (base >> (idx & ((1 << k) - 1))) & 1:
            t |= 1 << idx
    return t


# ------------------------------------------------------------------ the story
A, B, C = "A", "B", "C"
POS_ALL = {A: (T1[0], T1[1], 0), B: (T1[0], T1[1], 1), C: (T2[0], T2[1], 0)}
steps = []


def step(title, desc, graph, labels, new_nodes=(), new_edges=(), changed_fn=(), removed_edges=()):
    steps.append(dict(title=title, desc=desc, graph=copy.deepcopy(graph), labels=dict(labels),
                      new_nodes=list(new_nodes), new_edges=list(new_edges), changed_fn=list(changed_fn),
                      removed_edges=list(removed_edges)))


g = {A: {"dff": True, "inputs": [], "lut": lut_from(0b1, 0)}}
L = {A: "A = DFF(1)"}
step("One node", "Node A: a flip-flop whose LUT outputs constant 1. No edges yet.", g, L, new_nodes=[A])

g[A] = {"dff": True, "inputs": [A], "lut": lut_from(0b01, 1)}
L[A] = "A = DFF(NOT A)"
step("Add a self-edge", "A feeds back into itself through NOT: a toggle flip-flop.", g, L,
     new_edges=[(A, A)], changed_fn=[A])

g[B] = {"dff": True, "inputs": [A, B], "lut": lut_from(0b0110, 2)}
L[B] = "B = DFF(A XOR B)"
step("Add node B in the same tile", "B toggles whenever A is 1: A and B form a 2-bit counter.", g, L,
     new_nodes=[B], new_edges=[(A, B), (B, B)])

g[C] = {"dff": True, "inputs": [A, B], "lut": lut_from(0b1000, 2)}
L[C] = "C = DFF(A AND B)"
step("Add node C in the next tile", "C sits in the tile to the right and reads A and B through neighbour links.",
     g, L, new_nodes=[C], new_edges=[(A, C), (B, C)])

g[C] = {"dff": True, "inputs": [A, B], "lut": lut_from(0b1110, 2)}
L[C] = "C = DFF(A OR B)"
step("Change C's function", "Same edges, new truth table: only C's LUT bits change.", g, L, changed_fn=[C])

g[C] = {"dff": True, "inputs": [A], "lut": lut_from(0b10, 1)}
L[C] = "C = DFF(A)"
step("Remove the edge B -> C", "C now copies A one clock later. The B -> C route is cleared.", g, L, changed_fn=[C],
     removed_edges=[(B, C)])

# ------------------------------------------------------------------ bit annotation tables
BITINFO = {}                       # (r, c) -> (kind, subset name)
for j in range(8):
    for k in range(16):
        BITINFO[G.lut_pos(j, k)] = ("lut", f"LC{j} LUT")
    BITINFO[G.dff_pos(j)] = ("dff", f"LC{j} DffEnable")
for name, bits in G.MUX_BITS.items():
    kind = "track" if name.startswith("local_g") else "lcin"
    for b in bits:
        BITINFO[b] = (kind, name)
for r, c, v in G.CLK_PAT:
    BITINFO[(r, c)] = ("clock", "clock select (lutff_global/clk)")
SUBSET_BITS = {}
for b, (kind, name) in BITINFO.items():
    SUBSET_BITS.setdefault(name, []).append(b)
for k in SUBSET_BITS:
    SUBSET_BITS[k].sort()
# full set of clock-select bits (pattern for every global network)
clkbits = sorted({(int(m.group(2)), int(m.group(3))) for e in G.DB
                  if e[1] == "buffer" and e[3] == "lutff_global/clk"
                  for m in (re.match(r"(!?)B(\d+)\[(\d+)\]", x) for x in e[0])})
SUBSET_BITS["clock select (lutff_global/clk)"] = clkbits
for b in clkbits:
    BITINFO[b] = ("clock", "clock select (lutff_global/clk)")
LUT_ORDER = {j: [G.lut_pos(j, k) for k in range(16)] for j in range(8)}


def bname(b):
    return f"B{b[0]}[{b[1]}]"


def decode_subset(name, rows):
    """Meaning of a subset's current value."""
    if name.endswith("LUT"):
        j = int(name[2])
        v = sum((rows[r][c] == "1") << k for k, (r, c) in enumerate(LUT_ORDER[j]))
        return f"0x{v:04X}"
    if name.endswith("DffEnable"):
        r, c = SUBSET_BITS[name][0]
        return "registered" if rows[r][c] == "1" else "combinational"
    dst = "lutff_global/clk" if name.startswith("clock") else name
    for e in G.DB:
        if e[1] == "buffer" and e[3] == dst:
            if all((rows[int(m.group(2))][int(m.group(3))] == ("0" if m.group(1) else "1"))
                   for m in (re.match(r"(!?)B(\d+)\[(\d+)\]", x) for x in e[0])):
                return e[2]
    return "off"


def subset_value(name, rows):
    bits = LUT_ORDER[int(name[2])] if name.endswith("LUT") else SUBSET_BITS[name]
    if name.endswith("LUT"):
        return "".join(rows[r][c] for r, c in reversed(bits))       # k = 15 ... 0
    return "".join(rows[r][c] for r, c in bits)


# ------------------------------------------------------------------ compile + verify each step
template = G.load_template()
prev_ic, prev_routes = template, {}
out_steps = []
for si, st in enumerate(steps):
    gr = st["graph"]
    pos = {n: POS_ALL[n] for n in gr}
    routes = {}
    ic, phys = G.compile_graph(gr, template, pos, seed=0, prefer=prev_routes, routes_out=routes)
    asc = os.path.join(G.BUILD, f"story{si}.asc")
    ic.write_file(asc)
    G.run(f"icepack {asc} {G.BUILD}/story{si}.bin")
    G.run(f"iceunpack {G.BUILD}/story{si}.bin {G.BUILD}/story{si}_rt.asc")
    rt = icebox.iceconfig()
    rt.read_file(f"{G.BUILD}/story{si}_rt.asc")
    back = G.decompile(rt, sorted({p[:2] for p in pos.values()}))
    same = G.canon(back) == G.canon(phys)
    mism, tog, ncyc = G.simulate_compare(gr, pos, f"{G.BUILD}/story{si}_rt.asc", f"story{si}")
    # diffs
    changes = []
    for t in (T1, T2):
        a, b = prev_ic.logic_tiles[t], ic.logic_tiles[t]
        for r in range(16):
            for c in range(54):
                if a[r][c] != b[r][c]:
                    kind, name = BITINFO.get((r, c), ("other", "?"))
                    changes.append({"tile": t, "r": r, "c": c, "old": a[r][c], "new": b[r][c],
                                    "kind": kind, "subset": name})
    subsets = []
    seen = set()
    for ch in changes:
        key = (tuple(ch["tile"]), ch["subset"])
        if key in seen:
            continue
        seen.add(key)
        t = ch["tile"]
        ra, rb = prev_ic.logic_tiles[t], ic.logic_tiles[t]
        bits = LUT_ORDER[int(ch["subset"][2])] if ch["subset"].endswith("LUT") else SUBSET_BITS[ch["subset"]]
        subsets.append({"tile": t, "subset": ch["subset"], "kind": ch["kind"],
                        "bits": [bname(x) for x in bits],
                        "before": subset_value(ch["subset"], ra), "after": subset_value(ch["subset"], rb),
                        "meaning_before": decode_subset(ch["subset"], ra),
                        "meaning_after": decode_subset(ch["subset"], rb),
                        "nchanged": sum(1 for x in changes if tuple(x["tile"]) == tuple(t) and x["subset"] == ch["subset"])})
    # name the graph element behind each subset
    at = {tuple(v): n for n, v in pos.items()}
    track_sig = {t: {tr: sig for sig, tr in routes[t]["track"].items()} for t in routes}

    def who(tile, meaning):
        m = re.match(r"lutff_(\d)/out$", meaning)
        if m:
            return at.get((tile[0], tile[1], int(m.group(1))))
        m = re.match(r"neigh_op_(\w+)_(\d)$", meaning)
        if m:
            dx, dy = G.DIRS[m.group(1)]
            return at.get((tile[0] + dx, tile[1] + dy, int(m.group(2))))
        if meaning.startswith("local_g"):
            sig = track_sig.get(tuple(tile), {}).get(meaning)
            if sig:
                return at.get((tile[0] + sig[0], tile[1] + sig[1], sig[2]))
        return None

    for sb in subsets:
        t = tuple(sb["tile"])
        m = re.match(r"LC(\d)", sb["subset"])
        if m:
            sb["node"] = at.get((t[0], t[1], int(m.group(1))))
        m = re.match(r"lutff_(\d)/in_(\d)", sb["subset"])
        if m:
            sb["node"] = at.get((t[0], t[1], int(m.group(1))))
            sb["phys_in"] = int(m.group(2))
        if sb["subset"].startswith("local_g"):
            sb["node"] = None
        sb["carries"] = None
        if sb["meaning_after"] != "off":
            sb["carries"] = who(t, sb["meaning_after"])
        elif sb["meaning_before"] != "off":
            psig = {tr: sg for sg, tr in prev_routes.get(t, {}).get("track", {}).items()}
            mm = sb["meaning_before"]
            if mm.startswith("local_g") and mm in psig:
                sg = psig[mm]
                sb["carries"] = at.get((t[0] + sg[0], t[1] + sg[1], sg[2]))
            else:
                sb["carries"] = who(t, mm)
    # pin map: which physical input carries which logical source, via which track
    pins = {}
    for n in gr:
        t = pos[n][:2]
        perm = routes[t]["perm"][n]
        lst = []
        for li, k in enumerate(perm):
            s = gr[n]["inputs"][li]
            sig = (pos[s][0] - t[0], pos[s][1] - t[1], pos[s][2])
            lst.append({"src": s, "phys_in": k, "track": routes[t]["track"][sig]})
        pins[n] = lst
    # classify every bit of the two tiles for colouring
    kinds = {}
    for t in (T1, T2):
        kinds[str(t)] = [[BITINFO.get((r, c), ("other", ""))[0] for c in range(54)] for r in range(16)]
    out_steps.append({
        "title": st["title"], "desc": st["desc"], "labels": st["labels"],
        "new_nodes": st["new_nodes"], "new_edges": st["new_edges"], "changed_fn": st["changed_fn"],
        "removed_edges": st["removed_edges"],
        "graph": {n: {"dff": v["dff"], "inputs": v["inputs"], "lut": v["lut"]} for n, v in gr.items()},
        "pos": {n: list(p) for n, p in pos.items()},
        "tiles": {str(T1): ic.logic_tiles[T1], str(T2): ic.logic_tiles[T2]},
        "changes": changes, "subsets": subsets, "pins": pins,
        "verify": {"decompile_equal": same, "sim_mismatch": mism, "cycles": ncyc,
                   "unobserved": G.simulate_compare.unobserved},
    })
    print(f"step {si}: {st['title']}: {len(changes)} bits changed, decompile={same}, sim mismatches={mism}, unobservable={G.simulate_compare.unobserved}")
    prev_ic, prev_routes = ic, routes

# ------------------------------------------------------------------ dictionary tables
lut_table = [{"k": k, "in": [(k >> b) & 1 for b in range(4)], "row_off": G.lut_pos(0, k)[0],
              "col": G.lut_pos(0, k)[1]} for k in range(16)]
dirs_by_group = {}
for gi in range(4):
    for i in range(8):
        srcs = G.TRACK_SRC[f"local_g{gi}_{i}"]
        names = []
        for (dx, dy, li) in srcs:
            if (dx, dy) == (0, 0):
                names.append("own LC")
            else:
                names.append(next(d for d, v in G.DIRS.items() if v == (dx, dy)))
        dirs_by_group.setdefault(gi, set()).add(tuple(sorted(names)))
dirs_by_group = {gi: sorted(v) for gi, v in dirs_by_group.items()}
track_example = []
for e in G.DB:
    if e[1] == "buffer" and e[3] == "local_g0_0":
        val = {re.sub("!", "", x): ("0" if x.startswith("!") else "1") for x in e[0]}
        track_example.append({"src": e[2], "value": "".join(val[bname(b)] for b in SUBSET_BITS["local_g0_0"]),
                              "local": e[2].startswith("lutff") or e[2].startswith("neigh")})
track_example.sort(key=lambda d: (not d["local"], d["src"]))
lcin_example = []
for e in G.DB:
    if e[1] == "buffer" and e[3] == "lutff_0/in_0":
        val = {re.sub("!", "", x): ("0" if x.startswith("!") else "1") for x in e[0]}
        lcin_example.append({"src": e[2], "value": "".join(val[bname(b)] for b in SUBSET_BITS["lutff_0/in_0"])})
lcin_example.sort(key=lambda d: d["value"])
lcin_tracks = {f"{j},{k}": sorted(G.LCIN[(j, k)]) for j in range(8) for k in range(4)}

story = {
    "steps": out_steps, "T1": T1, "T2": T2,
    "lut_table": lut_table, "dirs_by_group": dirs_by_group,
    "track_example": {"bits": [bname(b) for b in SUBSET_BITS["local_g0_0"]], "rows": track_example},
    "lcin_example": {"bits": [bname(b) for b in SUBSET_BITS["lutff_0/in_0"]], "rows": lcin_example},
    "lcin_tracks": lcin_tracks,
    "clk_bits": [bname(b) for b in clkbits], "clk_pat": [f"{'' if v == '1' else '!'}B{r}[{c}]" for r, c, v in G.CLK_PAT],
    "dff_pos": {j: bname(G.dff_pos(j)) for j in range(8)},
    "kinds": [[BITINFO.get((r, c), ("other", ""))[0] for c in range(54)] for r in range(16)],
}
json.dump(story, open(os.path.join(HERE, "story.json"), "w"), indent=1, default=list)

# ------------------------------------------------------------------ figures
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})


def tint(h, a):
    h = h.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(255 - (255 - v) * a):02x}" for v in rgb)


def tile_frame(ax):
    ax.set_xlim(0, 54)
    ax.set_ylim(16, 0)
    ax.set_aspect("equal")
    ax.set_xticks([c + 0.5 for c in range(0, 54, 2)])
    ax.set_xticklabels([str(c) for c in range(0, 54, 2)], fontsize=6.5, color=MUTED)
    ax.set_yticks([r + 0.5 for r in range(16)])
    ax.set_yticklabels([f"B{r}" for r in range(16)], fontsize=7, color=MUTED)
    ax.tick_params(length=0, pad=2)
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)


def cell(ax, r, c, fc, label=None, tc="white", fs=5.5):
    ax.add_patch(Rectangle((c + 0.06, r + 0.06), 0.88, 0.88, facecolor=fc, edgecolor="none"))
    if label is not None:
        ax.text(c + 0.5, r + 0.53, label, ha="center", va="center", fontsize=fs, color=tc, fontweight="bold")


# F1: where LC0's bits live
fig, ax = plt.subplots(figsize=(12.4, 4.0))
tile_frame(ax)
for r in range(16):
    for c in range(54):
        kind = BITINFO.get((r, c), ("other", ""))[0]
        cell(ax, r, c, tint(COL.get(kind, "#9a9a96"), 0.13) if kind in COL else "#f1f1ef")
for k, (r, c) in enumerate(LUT_ORDER[0]):
    cell(ax, r, c, COL["lut"], str(k))
r, c = G.dff_pos(0)
cell(ax, r, c, COL["dff"], "D")
for k in range(4):
    for (r, c) in SUBSET_BITS[f"lutff_0/in_{k}"]:
        cell(ax, r, c, COL["lcin"], f"i{k}")
for (r, c) in clkbits:
    cell(ax, r, c, COL["clock"], "clk", fs=4.5)
for j in range(8):
    ax.text(55.0, 2 * j + 1, f"LC{j}", va="center", fontsize=7.5, color=MUTED)
fig.savefig(os.path.join(FIG, "lc0_map.png"), dpi=220, bbox_inches="tight", pad_inches=0.04)
plt.close(fig)

# F2: track mux groups
fig, ax = plt.subplots(figsize=(12.4, 4.0))
tile_frame(ax)
for r in range(16):
    for c in range(54):
        cell(ax, r, c, "#f1f1ef")
for name, bits in SUBSET_BITS.items():
    m = re.match(r"local_g(\d)_(\d)$", name)
    if m:
        gi = int(m.group(1))
        shade = [COL["track"], "#c98500", "#f2bd4d", "#a86f00"][gi]
        for (r, c) in bits:
            cell(ax, r, c, shade, f"{m.group(1)}.{m.group(2)}", tc=INK if gi == 2 else "white", fs=4.6)
for j in range(8):
    ax.text(55.0, 2 * j + 1, f"LC{j}", va="center", fontsize=7.5, color=MUTED)
fig.savefig(os.path.join(FIG, "track_map.png"), dpi=220, bbox_inches="tight", pad_inches=0.04)
plt.close(fig)


# F3: graph per step
def draw_graph(si, st):
    ROWS, DY, Y0 = 4, 2.0, 1.75
    fig, ax = plt.subplots(figsize=(6.2, 5.0))
    ax.set_xlim(-0.9, 12.1)
    ax.set_ylim(10.0, 0)
    ax.axis("off")
    tiles = {str(T1): 0.2, str(T2): 5.8}
    for tname, x0 in tiles.items():
        ax.add_patch(FancyBboxPatch((x0, 0.9), 5.2, 8.25, boxstyle="round,pad=0,rounding_size=0.25",
                                    facecolor="#f3f6f9", edgecolor="#d5dce3", linewidth=1.2))
        ax.text(x0 + 2.6, 0.55, f"tile {tname}", ha="center", va="center", fontsize=11, color=MUTED)
        ax.text(x0 + 2.6, 9.55, "LC4–LC7 empty", ha="center", va="center", fontsize=9, color="#9aa4ae")
        for j in range(ROWS):
            y = Y0 + j * DY
            ax.add_patch(FancyBboxPatch((x0 + 0.35, y - 0.55), 4.5, 1.1, boxstyle="round,pad=0,rounding_size=0.12",
                                        facecolor="white", edgecolor="#e1e6eb", linewidth=0.8))
            if x0 < 1:
                ax.text(x0 - 0.15, y, f"LC{j}", va="center", ha="right", fontsize=8.5, color="#9aa4ae")
            else:
                ax.text(x0 + 5.35, y, f"LC{j}", va="center", ha="left", fontsize=8.5, color="#9aa4ae")
    xy, side = {}, {}
    for n, p in st["pos"].items():
        x0 = tiles[str((p[0], p[1]))]
        left_tile = x0 < 1
        xy[n] = (x0 + (3.95 if left_tile else 1.25), Y0 + p[2] * DY)
        side[n] = "left" if left_tile else "right"
    for (s, d) in [(s, n) for n, v in st["graph"].items() for s in v["inputs"]]:
        new = [s, d] in [list(e) for e in st["new_edges"]]
        col = INK if new else "#9aa4ae"
        lw = 2.4 if new else 1.4
        if s == d:
            x, y = xy[s]
            arr = FancyArrowPatch((x - 0.22, y - 0.32), (x + 0.22, y - 0.32), connectionstyle="arc3,rad=-1.9",
                                  arrowstyle="-|>", mutation_scale=12, color=col, linewidth=lw)
        else:
            (x1, y1), (x2, y2) = xy[s], xy[d]
            if x1 == x2:          # same tile: arc on the side facing the other tile
                off = 0.3 if side[s] == "left" else -0.3
                arr = FancyArrowPatch((x1 + off, y1 + 0.25), (x2 + off, y2 - 0.25),
                                      connectionstyle=f"arc3,rad={0.55 if side[s] == 'left' else -0.55}",
                                      arrowstyle="-|>", mutation_scale=13, color=col, linewidth=lw)
            else:
                arr = FancyArrowPatch((x1, y1), (x2, y2), connectionstyle="arc3,rad=0.0", arrowstyle="-|>",
                                      mutation_scale=14, color=col, linewidth=lw, shrinkA=16, shrinkB=16)
        ax.add_patch(arr)
    for (s, d) in st.get("removed_edges", []):
        (x1, y1), (x2, y2) = xy[s], xy[d]
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, color="#e34948",
                                     linewidth=2.0, linestyle=(0, (4, 3)), shrinkA=16, shrinkB=16))
        ax.text((x1 + x2) / 2 + 0.2, (y1 + y2) / 2 + 0.35, "removed", fontsize=9, color="#e34948")
    for n, (x, y) in xy.items():
        new = n in st["new_nodes"] or n in st["changed_fn"]
        ax.add_patch(Circle((x, y), 0.36, facecolor=COL["lut"] if new else "#6f7f90",
                            edgecolor="white", linewidth=1.5, zorder=5))
        ax.text(x, y + 0.01, n, ha="center", va="center", fontsize=12, color="white", fontweight="bold", zorder=6)
        lab = st["labels"][n].split("= ")[1]
        if side[n] == "left":
            ax.text(x - 0.55, y, lab, va="center", ha="right", fontsize=9.5, color=INK if new else MUTED,
                    zorder=6, fontweight="bold" if new else "normal")
        else:
            ax.text(x + 0.55, y, lab, va="center", ha="left", fontsize=9.5, color=INK if new else MUTED,
                    zorder=6, fontweight="bold" if new else "normal")
    fig.savefig(os.path.join(FIG, f"graph_step{si}.png"), dpi=220, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


for si, st in enumerate(out_steps):
    draw_graph(si, st)
print("wrote story.json and figures")
