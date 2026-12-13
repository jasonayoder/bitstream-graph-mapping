"""Figures of the learning pages (docs/learn/), generated from bgm's own code where possible so they stay true.

    python docs/learn/figures/make_figures.py        # writes the PNGs next to this script

- modes_layouts.png: where each fabric mode puts its nodes on the chip (positions from ``mode.tile``/``lc_of``)
- zigzag_why.png: why 4-input nodes need the zigzag (the local-track budget per direction, journal 13)
- mode_examples.png: example circuits of the 1- and 2-input modes (a random genome decoded by bgm)
- twoin_node.png: one ``twoin`` node and its 11 genome bits (bit layout from ``TwoIn.node_bits`` / ``ibits``)
- microbial_ring.png, map_elites.png: the two algorithm ideas, drawn schematically
- stream_timing.png: one clocked evaluation, simulated with ``bgm.models.step.simulate`` (a 2-cycle delay line)
- tone_segments.png, edge_windows.png: the timed measurements of the timed-analog-measurement firmware

Colours: the colour-blind-safe reference palette also used by ``bgm report`` (blue, orange, green).
"""

from __future__ import annotations

import os
import random

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, GREEN = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, MUTED, GRID, SURF = "#111111", "#52514e", "#a9a8a3", "#e4e3df", "#fcfcfb"


def _clean(ax):
    """Remove axes decoration for diagram-style panels."""
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def _save(fig, name):
    """Save a figure next to this script and report it."""
    fig.savefig(os.path.join(HERE, name), facecolor="white")
    plt.close(fig)
    print("wrote", name)


def modes_layouts():
    """A 4×4 corner of each mode, drawn at the real chip tiles (x right, y up): nodes, logic-cell index, neighbours."""
    from bgm.modes import get_mode

    specs = [
        ("twoin", {"preset": "fabric8"}, "twoin: 2 of N/S/E/W (+ own, 0)\none node per tile"),
        ("onein", {}, "onein: 1 input chosen\none node per tile"),
        ("zigzag", {}, "zigzag: 4 inputs, rows shifted\nin a period-3 zigzag"),
        ("alt4", {}, "alt4: 4 inputs, LC alternates\nwith the column (50 %)"),
        ("thompson", {}, "thompson: one cell = 5 LCs\n(function unit F + 4 outputs)"),
    ]
    fig, axes = plt.subplots(1, 5, figsize=(15, 3.6), dpi=150)
    for ax, (name, kw, title) in zip(axes, specs):
        m = get_mode(name, **kw)
        pos = {(u, v): m.tile(u, v) for u in range(4) for v in range(4)}
        xs = [p[0] for p in pos.values()]
        ys = [p[1] for p in pos.values()]
        for x in range(min(xs) - 1, max(xs) + 2):
            for y in range(min(ys), max(ys) + 1):
                ax.add_patch(Rectangle((x - 0.45, y - 0.45), 0.9, 0.9, fc=SURF, ec=GRID, lw=0.8))
        for (u, v), (x, y) in pos.items():
            for du, dv in ((1, 0), (0, 1)):
                q = (u + du, v + dv)
                if q in pos:
                    ax.plot([x, pos[q][0]], [y, pos[q][1]], color=MUTED, lw=1.2, zorder=1)
        for (u, v), (x, y) in pos.items():
            if name == "thompson":
                for dx, dy in ((0, 0), (0, 0.27), (0, -0.27), (0.27, 0), (-0.27, 0)):
                    ax.add_patch(plt.Circle((x + dx, y + dy), 0.09, color=BLUE if (dx, dy) == (0, 0) else GREEN))
            else:
                lc = m.lc_of(u, v) if hasattr(m, "lc_of") else m.node_lc
                color = BLUE if lc % 2 == 0 else ORANGE
                ax.add_patch(plt.Circle((x, y), 0.22, color=color, zorder=2))
                ax.text(x, y, str(lc), ha="center", va="center", fontsize=6.5, color="white", zorder=3)
        ax.set_xlim(min(xs) - 1.6, max(xs) + 1.6)
        ax.set_ylim(min(ys) - 0.8, max(ys) + 0.8)
        ax.set_aspect("equal")
        _clean(ax)
        ax.set_title(title, fontsize=9, color=INK)
        ax.text(min(xs) - 1.4, min(ys) - 0.7, f"tiles x {min(xs)}–{max(xs)}, y {min(ys)}–{max(ys)}", fontsize=7,
                color=INK2)  # fmt: skip
    fig.text(0.01, 0.025, "Grey squares = logic tiles of the chip (x to the right, y up). Dots = nodes; the number is "
             "the logic cell (0–7) inside the tile that holds the node: blue = logic cell 0, orange = logic cell 1 "
             "(only alt4 uses two).\nLines = which neighbours a node can read. Thompson cells: blue = the function "
             "unit, green = its four output multiplexers (5 of the tile's 8 logic cells).", fontsize=7.5,
             color=INK2)  # fmt: skip
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    _save(fig, "modes_layouts.png")


def zigzag_why():
    """Why a plain square grid cannot give 4-input nodes and the zigzag can: the local-track budget per direction."""
    # direction of the neighbour's tile -> track group it arrives on (journal 13): A = g0/g1, B = g2/g3 (2 tracks each)
    group = {"top": "A", "bot": "A", "lft": "A", "bnr": "A", "rgt": "B", "tnl": "B", "tnr": "B", "bnl": "B"}
    off = {"top": (0, 1), "bot": (0, -1), "lft": (-1, 0), "rgt": (1, 0), "tnl": (-1, 1), "tnr": (1, 1),
           "bnl": (-1, -1), "bnr": (1, -1)}  # fmt: skip
    panels = [
        ("Square grid: N = top, S = bottom,\nW = left, E = right", {"N": "top", "S": "bot", "W": "lft", "E": "rgt"}),
        ("Zigzag, row type 1: N = top-left,\nS = bottom", {"N": "tnl", "S": "bot", "W": "lft", "E": "rgt"}),
        ("Zigzag, row type 2: N = top-right,\nS = bottom-right", {"N": "tnr", "S": "bnr", "W": "lft", "E": "rgt"}),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), dpi=150)
    for ax, (title, dirs) in zip(axes, panels):
        for gx in (-1, 0, 1):
            for gy in (-1, 0, 1):
                ax.add_patch(Rectangle((gx - 0.45, gy - 0.45), 0.9, 0.9, fc=SURF, ec=GRID, lw=0.8))
        ax.add_patch(plt.Circle((0, 0), 0.2, color=INK))
        count = {"A": 0, "B": 0}
        for name, d in dirs.items():
            dx, dy = off[d]
            g = group[d]
            count[g] += 1
            color = BLUE if g == "A" else ORANGE
            ax.add_patch(plt.Circle((dx, dy), 0.16, color=color))
            ax.add_patch(FancyArrowPatch((dx * 0.82, dy * 0.82), (dx * 0.28, dy * 0.28), arrowstyle="-|>",
                                         mutation_scale=14, color=color, lw=2))  # fmt: skip
            ax.text(dx, dy - 0.32, name, ha="center", fontsize=9, color=INK)
        ok = count["A"] <= 2 and count["B"] <= 2
        ax.text(0, -1.85, f"blue tracks needed: {count['A']} of 2   ·   orange: {count['B']} of 2", ha="center",
                fontsize=9, color=INK)  # fmt: skip
        ax.text(0, -2.25, "fits: all 4 inputs" if ok else "does NOT fit: only 2 blue tracks", ha="center",
                fontsize=10, color=GREEN if ok else "#B84A17", fontweight="bold")  # fmt: skip
        ax.set_xlim(-1.7, 1.7)
        ax.set_ylim(-2.5, 1.7)
        ax.set_aspect("equal")
        _clean(ax)
        ax.set_title(title, fontsize=9.5, color=INK)
    fig.text(0.01, 0.015, "A neighbour's output enters a tile on only 2 of its local tracks, which 2 depending on the "
             "direction it comes from: blue = from top, bottom, left or bottom-right; orange = from right, top-left, "
             "top-right or bottom-left.", fontsize=8, color=INK2)  # fmt: skip
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    _save(fig, "zigzag_why.png")


NAMES2 = {0: "0", 1: "NOR", 2: "A·¬B", 3: "¬B", 4: "¬A·B", 5: "¬A", 6: "XOR", 7: "NAND", 8: "AND", 9: "XNOR",
          10: "A", 11: "A+¬B", 12: "B", 13: "¬A+B", 14: "OR", 15: "1"}  # fmt: skip
NAMES1 = {0: "0", 1: "NOT", 2: "BUF", 3: "1"}


def mode_examples():
    """Example circuits of the 1-input and 2-input modes: a random 4×4 genome decoded by bgm, inputs as arrows."""
    from bgm.modes import get_mode

    rnd = random.Random(7)
    one = get_mode("onein", W=4, H=4, clamp_input=False)
    two = get_mode("twoin", cols=(10, 11, 12, 13), rows=(23, 24, 25, 26), in_node=(0, 0), out_node=(3, 3),
                   inputs="news", clamp_input=False, edge_const=0)  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.4), dpi=150)
    for ax, m, title, names in (
        (axes[0], one, "onein: each node reads ONE neighbour (1 arrow)", NAMES1),
        (axes[1], two, "twoin: each node reads TWO sources (2 arrows: A, B)", NAMES2),
    ):
        ph = m.decode(m.random_genome(rnd), clocked=True)
        for (u, v), node in ph.nodes.items():
            for k, src in enumerate(node.inputs):
                label = "AB"[k] if len(node.inputs) == 2 else ""
                if src[0] == "node" and src[1] == (u, v):  # own output: a small loop
                    loop = FancyArrowPatch((u + 0.18, v + 0.2), (u - 0.18, v + 0.2), connectionstyle="arc3,rad=-1.6",
                                           arrowstyle="-|>", mutation_scale=10, color=ORANGE, lw=1.5)  # fmt: skip
                    ax.add_patch(loop)
                elif src[0] == "node":
                    su, sv = src[1]
                    ax.add_patch(FancyArrowPatch((su, sv), (u, v), shrinkA=20, shrinkB=20, arrowstyle="-|>",
                                                 mutation_scale=14, color=BLUE, lw=1.8,
                                                 connectionstyle=f"arc3,rad={0.18 if k else -0.18}"))  # fmt: skip
                    mx, my = (
                        (su + u) / 2 + (0.08 if k else -0.08) * (sv - v),
                        (sv + v) / 2 + (0.08 if k else -0.08) * (u - su),
                    )
                    if label:
                        ax.text(mx, my, label, fontsize=7, color=BLUE, ha="center", va="center",
                                bbox={"fc": "white", "ec": "none", "pad": 0.5})  # fmt: skip
                elif src[0] == "input":
                    ax.add_patch(FancyArrowPatch((u, v - 0.75), (u, v), shrinkB=20, arrowstyle="-|>",
                                                 mutation_scale=14, color=GREEN, lw=2))  # fmt: skip
                    ax.text(u, v - 0.85, "input", ha="center", va="top", fontsize=8, color=GREEN)
                else:  # constant (the "0" choice, or a side facing off the grid)
                    ax.text(u - 0.3 + 0.6 * k, v - 0.33, "0", ha="center", fontsize=8, color=INK2)
            reg = node.reg
            ax.add_patch(FancyBboxPatch((u - 0.22, v - 0.16), 0.44, 0.32, boxstyle="round,pad=0.03", fc="white",
                                        ec=INK, lw=2.4 if reg else 1.0))  # fmt: skip
            ax.text(u, v, names[node.func] + ("ᴿ" if reg else ""), ha="center", va="center", fontsize=8, color=INK)
        out = ph.outputs["out"][1]
        ax.add_patch(FancyArrowPatch((out[0] + 0.25, out[1]), (out[0] + 0.7, out[1]), arrowstyle="-|>",
                                     mutation_scale=14, color=GREEN, lw=2))  # fmt: skip
        ax.text(out[0] + 0.72, out[1] + 0.12, "output", fontsize=8, color=GREEN)
        ax.set_xlim(-0.6, 4.1)
        ax.set_ylim(-0.75, 3.55)
        ax.set_aspect("equal")
        _clean(ax)
        ax.set_title(title, fontsize=10, color=INK)
    fig.text(0.01, 0.02, "A random genome decoded by bgm on a 4×4 grid. Box = node, text = its function (BUF = copy, "
             "NOT = invert; ¬ = not, · = and, + = or); thick border and ᴿ = registered (output changes only at clock "
             "edges). Blue arrow = input from a neighbour (A, B = the node's two inputs; both may pick the same "
             "neighbour); 0 = the input faces off the grid and reads constant 0; green = the output pin. (twoin "
             "shown with inputs N/S/E/W; its own/0 option adds two more choices.)", fontsize=7.5, color=INK2,
             wrap=True)  # fmt: skip
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    _save(fig, "mode_examples.png")


def twoin_node():
    """Block diagram of one twoin node (own/0 input set) and its 11 genome bits."""
    from bgm.modes import get_mode

    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    ib = m.ibits
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=150)
    _clean(ax)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)

    def box(x, y, w, h, text, color):
        """A rounded box with centred text."""
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc="white", ec=color, lw=1.8))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9, color=INK)

    def arrow(a, b, color=INK2):
        """An arrow from point a to point b."""
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=12, color=color, lw=1.4))

    srcs = "N S E W own 0".split()
    for i, s in enumerate(srcs):
        y = 4.6 - i * 0.42
        ax.text(0.15, y, s, fontsize=8.5, color=INK2, va="center")
        arrow((0.55, y), (1.55, 3.95), MUTED)  # each input chooses from all six sources
        arrow((0.55, y), (1.55, 2.45), MUTED)
    box(1.6, 3.6, 1.3, 0.7, "input A\n(3 bits)", BLUE)
    box(1.6, 2.1, 1.3, 0.7, "input B\n(3 bits)", BLUE)
    box(3.6, 2.7, 1.8, 1.0, "truth table f\n(4 bits: f[a + 2b])", ORANGE)
    arrow((2.9, 3.95), (3.6, 3.35))
    arrow((2.9, 2.45), (3.6, 3.05))
    box(6.1, 2.7, 1.5, 1.0, "register?\n(1 bit)", GREEN)
    arrow((5.4, 3.2), (6.1, 3.2))
    arrow((7.6, 3.2), (8.6, 3.2))
    ax.text(8.7, 3.2, "node output →\nneighbours, and the\noutput pin if chosen", fontsize=8, va="center", color=INK)
    ax.text(6.85, 2.25, "on: output passes a flip-flop\n(changes only at clock edges)", fontsize=7, ha="center",
            color=INK2)  # fmt: skip
    # genome bits
    seg = [("A", ib, BLUE), ("B", ib, BLUE), ("f", 4, ORANGE), ("reg", 1, GREEN)]
    x = 1.75
    ax.text(0.15, 1.05, f"genome bits\nper node ({m.node_bits})", fontsize=8.5, va="center", color=INK)
    for label, n, color in seg:
        for k in range(n):
            ax.add_patch(Rectangle((x + k * 0.45, 0.8), 0.42, 0.5, fc=color, ec="white", alpha=0.85))
        ax.text(x + n * 0.45 / 2, 0.55, label, ha="center", fontsize=8, color=INK)
        x += n * 0.45 + 0.15
    ax.text(x + 0.2, 1.05, f"× 64 nodes + 8-bit pin gene = {m.genome_length} bits", fontsize=8.5, va="center",
            color=INK)  # fmt: skip
    ax.set_title("One twoin node: two input choices, a 2-input truth table, an optional register", fontsize=10,
                 loc="left", color=INK)  # fmt: skip
    _save(fig, "twoin_node.png")


def microbial_ring():
    """Harvey's microbial GA: a ring of 32 individuals, one tournament between neighbours within radius 2."""
    import math

    fig, ax = plt.subplots(figsize=(5.2, 5.2), dpi=150)
    _clean(ax)
    n, a, b = 32, 4, 6
    pts = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i, (x, y) in enumerate(pts):
        near = abs(i - a) <= 2 and i != a
        color = ORANGE if i == b else BLUE if i == a else ("#9cc1ee" if near else GRID)
        ax.add_patch(plt.Circle((x, y), 0.07, color=color))
    ax.add_patch(FancyArrowPatch(pts[a], pts[b], connectionstyle="arc3,rad=0.4", arrowstyle="-|>",
                                 mutation_scale=14, color=INK, lw=1.4))  # fmt: skip
    ax.text(0, 0.15, "1. pick a random individual (blue)\n2. pick a partner within ring distance 2\n"
            "   (light blue)\n3. the loser (orange) copies each gene of\n   the winner with probability 0.5,\n"
            "   then mutates, and is re-evaluated", ha="center", va="center", fontsize=8, color=INK)  # fmt: skip
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.25, 1.25)
    ax.set_aspect("equal")
    ax.set_title("Microbial GA: tournaments between neighbours on a ring", fontsize=9.5, color=INK)
    _save(fig, "microbial_ring.png")


def map_elites():
    """MAP-Elites: a grid of behaviour cells; a new genome enters its cell if empty or better than the occupant."""
    rnd = random.Random(3)
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=150)
    nx, ny = 8, 6
    for i in range(nx):
        for j in range(ny):
            filled = rnd.random() < 0.55
            v = rnd.random()
            ax.add_patch(Rectangle((i, j), 0.95, 0.95, fc=plt.cm.viridis(v) if filled else SURF, ec=GRID))
    ax.add_patch(Rectangle((5, 4), 0.95, 0.95, fill=False, ec=ORANGE, lw=2.5))
    ax.annotate("a new genome's behaviour\nfalls in this cell: it enters\nif the cell is empty, or\nreplaces "
                "the elite there\nif its fitness is higher", xy=(5.5, 4.5), xytext=(8.5, 3.0), fontsize=8, color=INK,
                arrowprops={"arrowstyle": "-|>", "color": INK})  # fmt: skip
    ax.set_xlim(0, 13)
    ax.set_ylim(0, ny)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("behaviour descriptor 1 (e.g. frequency)", fontsize=8.5, color=INK2)
    ax.set_ylabel("descriptor 2 (e.g. cone size)", fontsize=8.5, color=INK2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("MAP-Elites: keep the best genome of every kind of behaviour (colour = fitness)", fontsize=9.5,
                 loc="left", color=INK)  # fmt: skip
    _save(fig, "map_elites.png")


def stream_timing():
    """One clocked evaluation of a 2-cycle delay line, simulated with bgm's model. The output is sampled after each
    clock edge, so a delay of d cycles needs d + 1 registers (here 3 registered buffer nodes)."""
    from bgm.models.step import simulate
    from bgm.phenotype.model import Node, Phenotype

    buf = 0b10  # output = its single input
    ph = Phenotype({"r1": Node((("input", "in"),), buf, reg=True), "r2": Node((("node", "r1"),), buf, reg=True),
                    "r3": Node((("node", "r2"),), buf, reg=True)}, {"out": ("node", "r3")})  # fmt: skip
    bits = [0, 1, 1, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0]
    out = simulate(ph, bits).outputs["out"]
    target = [0, 0] + bits[:-2]
    fig, ax = plt.subplots(figsize=(9.5, 3.6), dpi=150)
    rows = [("input (pin 26)", bits, BLUE), ("output (pin 27), sampled", out, GREEN),
            ("target: input 2 cycles earlier", target, ORANGE)]  # fmt: skip
    for r, (label, seq, color) in enumerate(rows):
        y0 = 4 - 1.4 * r
        shift = 0.0 if r == 0 else 0.5  # input changes before edge t; registers (output) change at the edge
        xs, ys = [], []
        for t, b in enumerate(seq):
            xs += [t + shift, t + 1 + shift]
            ys += [y0 + 0.8 * b] * 2
        ax.plot(xs, ys, color=color, lw=2)
        ax.text(-0.3, y0 + 0.4, label, ha="right", va="center", fontsize=8.5, color=INK)
    y0 = 4 + 1.4
    for t in range(len(bits)):
        ax.plot([t, t + 0.5, t + 0.5, t + 1, t + 1], [y0, y0, y0 + 0.8, y0 + 0.8, y0], color=INK2, lw=1.2)
        ax.axvline(t + 0.5, color=GRID, lw=0.8, zorder=0)
        ax.text(t + 0.5, 0.95, str(t), ha="center", fontsize=6.5, color=INK2)
    ax.text(-0.3, y0 + 0.4, "clock (pin 35), edge t", ha="right", va="center", fontsize=8.5, color=INK)
    ax.set_xlim(-0.2, len(bits) + 0.2)
    ax.set_ylim(0.7, 7.6)
    _clean(ax)
    ax.set_title("Clocked digital stream: input bit t is set, then rising clock edge t (grey lines),\nthen the output "
                 "is sampled (simulated delay line d = 2: three registered nodes)", fontsize=9.5, loc="left",
                 color=INK)  # fmt: skip
    fig.subplots_adjust(left=0.25, right=0.98)
    _save(fig, "stream_timing.png")


def tone_segments():
    """A counterbalanced tone sequence (ABBA BAAB) and the output's high time per segment."""
    seq = list("ABBABAAB")
    high = [0.92, 0.08, 0.11, 0.9, 0.06, 0.88, 0.93, 0.1]
    fig, ax = plt.subplots(figsize=(9.5, 3.0), dpi=150)
    for i, (t, h) in enumerate(zip(seq, high)):
        color = BLUE if t == "A" else ORANGE
        ax.add_patch(Rectangle((i, 1.25), 0.96, 0.5, fc=color, alpha=0.85))
        ax.text(i + 0.48, 1.5, f"tone {t}", ha="center", va="center", color="white", fontsize=8)
        ax.add_patch(Rectangle((i, 0), 0.96 * h, 0.8, fc=GREEN))
        ax.add_patch(Rectangle((i, 0), 0.96, 0.8, fill=False, ec=GRID))
        ax.text(i + 0.48, -0.25, f"high {int(100 * h)} %", ha="center", fontsize=7.5, color=INK2)
    ax.text(-0.15, 1.5, "input: tone\n(pin 26)", ha="right", va="center", fontsize=8.5, color=INK)
    ax.text(-0.15, 0.4, "output high time\nper segment", ha="right", va="center", fontsize=8.5, color=INK)
    ax.set_xlim(-0.1, len(seq))
    ax.set_ylim(-0.5, 2.0)
    _clean(ax)
    ax.set_title("Tone discrimination: high during tone A, low during tone B (example values) — fitness compares "
                 "the two", fontsize=9.5, loc="left", color=INK)  # fmt: skip
    fig.subplots_adjust(left=0.17, right=0.98)
    _save(fig, "tone_segments.png")


def edge_windows():
    """The frequency measurement: a lead segment, then contiguous windows in which rising edges are counted."""
    from bgm.tasks.pulsecount import PulseCountStimulus

    st = PulseCountStimulus()
    fig, ax = plt.subplots(figsize=(9.5, 2.6), dpi=150)
    x = 0
    ax.add_patch(Rectangle((0, 0.2), st.lead_us / 1e3, 0.6, fc=GRID))
    ax.text(st.lead_us / 2e3, 0.5, f"lead\n{st.lead_us // 1000} ms\n(settling,\nnot scored)", ha="center",
            va="center", fontsize=7.5, color=INK)  # fmt: skip
    x = st.lead_us / 1e3
    counts = [2_001_412, 2_000_998, 2_001_305, 2_000_870, 2_001_150]
    for i, c in enumerate(counts[: st.windows]):
        w = st.window_us / 1e3
        ax.add_patch(Rectangle((x, 0.2), w * 0.98, 0.6, fc=BLUE, alpha=0.8))
        ax.text(x + w / 2, 0.5, f"window {i + 1}: {c:,} edges\n= {c / (w / 1e3) / 1e6:.3f} MHz", ha="center",
                va="center", fontsize=7, color="white")  # fmt: skip
        x += w
    ax.set_xlim(0, x + 5)
    ax.set_ylim(0, 1.1)
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel("time (ms)", fontsize=8.5, color=INK2)
    ax.set_title("Frequency tasks: rising edges of pin 27 counted by a hardware timer in back-to-back windows "
                 "(example counts)", fontsize=9.5, loc="left", color=INK)  # fmt: skip
    fig.tight_layout()
    _save(fig, "edge_windows.png")


def chip_floorplan():
    """The iCE40UP5K as bgm sees it: tile types from IceStorm's database, the IO tiles of pins 26/27/35, fabric8."""
    from bgm.chip.env import empty_chip

    ic = empty_chip()
    kinds = [
        ("logic tile (8 logic cells)", ic.logic_tiles, "#9cc1ee"),
        ("RAM", list(ic.ramb_tiles) + list(ic.ramt_tiles), "#f2b48f"),
        ("IO (pins)", ic.io_tiles, "#9ad9bd"),
        ("DSP (multiplier)", [t for d in ic.dsp_tiles for t in d], "#c9b3e6"),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 9.2), dpi=150)
    for label, tiles, color in kinds:
        for x, y in tiles:
            ax.add_patch(Rectangle((x - 0.45, y - 0.45), 0.9, 0.9, fc=color, ec="white", lw=0.5))
        ax.add_patch(Rectangle((0, 0), 0, 0, fc=color, label=f"{label}: {len(tiles)}"))
    ax.add_patch(Rectangle((9.5, 22.5), 8, 8, fill=False, ec=INK, lw=2, label="fabric8: the standard 8×8 grid"))
    for (x, y), txt in (((18, 31), "pins 26, 27"), ((12, 31), "pin 35 (clock)")):
        ax.annotate(
            txt,
            xy=(x, y),
            xytext=(x + (2 if x > 15 else -9), y + 2.2),
            fontsize=8,
            color=INK,
            arrowprops={"arrowstyle": "-|>", "color": INK},
        )
    ax.set_xlim(-1, ic.max_x + 1)
    ax.set_ylim(-1, ic.max_y + 4)
    ax.set_aspect("equal")
    ax.set_xlabel("x (tile column)", fontsize=8.5, color=INK2)
    ax.set_ylabel("y (tile row)", fontsize=8.5, color=INK2)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=False, fontsize=8)
    ax.set_title(
        "The iCE40UP5K: 660 logic tiles in three islands, two RAM columns, IO along top and bottom",
        fontsize=9.5,
        loc="left",
        color=INK,
    )
    fig.tight_layout()
    _save(fig, "chip_floorplan.png")


def gray_code():
    """The output-pin gene: 4-bit Gray code -> value -> row (value × 8 // 16), from bgm's own gray_to_int."""
    from bgm.modes.twoin import gray_to_int

    fig, ax = plt.subplots(figsize=(9.5, 3.4), dpi=150)
    _clean(ax)
    codes = sorted(range(16), key=lambda g: gray_to_int([(g >> (3 - i)) & 1 for i in range(4)]))
    for i, g in enumerate(codes):
        bits = [(g >> (3 - k)) & 1 for k in range(4)]
        val = gray_to_int(bits)
        x = i * 0.6
        for k, b in enumerate(bits):
            ax.add_patch(Rectangle((x, 2.2 - k * 0.32), 0.5, 0.28, fc=BLUE if b else SURF, ec=GRID))
        ax.text(x + 0.25, 0.75, str(val), ha="center", fontsize=9, color=INK)
        ax.text(x + 0.25, 0.3, str(val * 8 // 16), ha="center", fontsize=9, color=ORANGE, fontweight="bold")
    ax.text(-0.15, 1.9, "gene bits\n(Gray code)", ha="right", va="center", fontsize=8.5, color=INK)
    ax.text(-0.15, 0.8, "value", ha="right", va="center", fontsize=8.5, color=INK)
    ax.text(-0.15, 0.35, "row on 8×8", ha="right", va="center", fontsize=8.5, color=ORANGE)
    ax.set_xlim(-1.6, 16 * 0.6)
    ax.set_ylim(0.1, 2.75)
    ax.set_title(
        "Gray code: neighbouring values differ in exactly one bit (blue = 1): the next row is always one mutation away",
        fontsize=9.5,
        loc="left",
        color=INK,
    )
    fig.tight_layout()
    _save(fig, "gray_code.png")


def settling():
    """Settling: a loop through OR (a latch) settles after every input change; a loop through NOT never settles."""
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.3), dpi=150)
    xin = [0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0]  # the latch's input: a short pulse
    v, latch, osc, w = 0, [], [], 0
    for x in xin:  # one value per settling sweep, as the step model sweeps a loop (Gauss-Seidel)
        v = v | x
        latch.append(v)
        w = 1 - w
        osc.append(w)

    def wave(ax, seq, y0, color, label):
        xs, ys = [], []
        for t, b in enumerate(seq):
            xs += [t, t + 1]
            ys += [y0 + 0.8 * b] * 2
        ax.plot(xs, ys, color=color, lw=2)
        ax.text(-0.3, y0 + 0.4, label, ha="right", va="center", fontsize=8, color=INK)

    wave(axes[0], xin, 1.3, BLUE, "input x")
    wave(axes[0], latch, 0, GREEN, "node = node OR x")
    axes[0].set_title("Latch (loop through OR): settles; remembers the pulse", fontsize=8.5, color=INK, loc="left")
    wave(axes[1], osc, 0, ORANGE, "node = NOT node")
    axes[1].set_title("Loop through NOT: never settles (converged = False)", fontsize=8.5, color=INK, loc="left")
    for ax in axes:
        _clean(ax)
        ax.set_xlim(-0.2, len(xin) + 0.2)
        ax.set_ylim(-0.3, 2.3)
        ax.text(len(xin) / 2, -0.25, "settling sweeps →", ha="center", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0.06, 0, 1, 1))
    _save(fig, "settling.png")


def task_diagrams():
    """The five digital tasks as timing diagrams: input, target, and the unscored cycles, from bgm's own episodes."""
    from bgm.tasks import get_task

    tasks = [
        ("delay-line", {"d": 2}, "delay line d = 2: target = input 2 cycles earlier"),
        ("seq-detect", {"pattern": "101"}, "sequence detector 101: target 1 in the cycle the input completes 1, 0, 1"),
        ("pulse-counter", {"k": 1}, "pulse counter k = 1: target = bit 1 of the count of 1s so far"),
        ("debounce", {"m": 3}, "debounce m = 3: target follows the input once it was stable 3 cycles"),
        ("tone-discrim", {"target": 8}, "tone discrimination T = 8: target 1 only for period-8 square waves"),
    ]
    n = 32
    fig, axes = plt.subplots(len(tasks), 1, figsize=(9.5, 9.0), dpi=150)
    for ax, (name, kw, title) in zip(axes, tasks):
        t = get_task(name, **kw)
        eps = t.episodes("train", 1)
        if name == "tone-discrim":  # show one period-8 presentation followed by a period-4 one
            e8 = next(e for e in eps if e.meta["T"] == 8)
            e4 = next(e for e in eps if e.meta["T"] == 4)
            inp = e8.inputs[40:56] + e4.inputs[40:56]
            tgt = e8.targets[40:56] + e4.targets[40:56]
            mask = e8.mask[40:56] + e4.mask[40:56]
        else:
            ep = eps[0]
            inp, tgt, mask = ep.inputs[:n], ep.targets[:n], ep.mask[:n]
        for c in range(n):
            if not mask[c]:
                ax.add_patch(Rectangle((c, -0.2), 1, 3.0, fc=GRID, ec="none"))
        for row, (seq, color, label) in enumerate(((inp, BLUE, "input"), (tgt, ORANGE, "target"))):
            y0 = 1.5 - 1.5 * row
            xs, ys = [], []
            for c, b in enumerate(seq):
                xs += [c, c + 1]
                ys += [y0 + 0.9 * b] * 2
            ax.plot(xs, ys, color=color, lw=2)
            ax.text(-0.5, y0 + 0.45, label, ha="right", va="center", fontsize=8, color=INK)
        ax.set_xlim(-0.2, n + 0.2)
        ax.set_ylim(-0.3, 2.7)
        _clean(ax)
        ax.set_title(title, fontsize=9, loc="left", color=INK)
    fig.text(
        0.01,
        0.01,
        "Grey = cycles that are not scored (warm-up after a reset or a change of tone). First 32 cycles "
        "of a training episode, generated by bgm's tasks.",
        fontsize=8,
        color=INK2,
    )
    fig.tight_layout(rect=(0.08, 0.03, 1, 1))
    _save(fig, "task_diagrams.png")


def balanced_accuracy():
    """Why balanced accuracy: plain accuracy rewards a constant output when the target is mostly 0."""
    from bgm.tasks import get_task
    from bgm.tasks.base import balanced_accuracy as bacc
    from bgm.tasks.base import scored_pairs

    t = get_task("seq-detect", pattern="101")
    eps = t.episodes("train", 1)
    targets = [tt for e in eps for tt, m in zip(e.targets, e.mask) if m]
    ones = sum(targets) / len(targets)
    rnd = random.Random(1)
    flat = [b for e in eps for b in e.targets]
    cands = {
        "always 0": [0] * len(flat),
        "always 1": [1] * len(flat),
        "random": [rnd.randint(0, 1) for _ in flat],
        "perfect": flat,
    }
    rows = []
    for name, outs in cands.items():
        pairs = list(scored_pairs(eps, outs))
        acc = sum(1 for a, b in pairs if a == b) / len(pairs)
        rows.append((name, acc, bacc(pairs)))
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    w = 0.36
    for i, (_name, acc, ba) in enumerate(rows):
        ax.bar(i - w / 2 - 0.01, acc, w, color=MUTED, label="plain accuracy" if i == 0 else None)
        ax.bar(i + w / 2 + 0.01, ba, w, color=BLUE, label="balanced accuracy" if i == 0 else None)
        ax.text(i - w / 2 - 0.01, acc + 0.02, f"{acc:.2f}", ha="center", fontsize=8, color=INK2)
        ax.text(i + w / 2 + 0.01, ba + 0.02, f"{ba:.2f}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(range(len(rows)), [r[0] for r in rows], fontsize=9)
    ax.set_ylim(0, 1.15)
    ax.axhline(0.5, color=GRID, lw=1, zorder=0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title(
        f"Sequence detector 101: only {100 * ones:.0f} % of scored cycles have target 1 — a constant 0 looks "
        "good on plain accuracy",
        fontsize=9,
        loc="left",
        color=INK,
    )
    fig.tight_layout()
    _save(fig, "balanced_accuracy.png")


def eh_timeline():
    """A short timeline of evolvable hardware and of this project (only well-documented milestones), drawn
    vertically so it reads on a phone."""
    events = [
        (1993, "Higuchi et al.: 'evolvable hardware' on reconfigurable chips"),
        (1996, "Thompson: a tone discriminator evolved intrinsically on a Xilinx XC6200"),
        (1999, "Thompson, Layzell, Zebulum: explorations in design space (unconventional circuits)"),
        (2000, "Miller & Thomson: Cartesian genetic programming (circuits as graphs)"),
        (2002, "Bird & Layzell: the 'evolved radio' (evolution exploits its environment)"),
        (2015, "Mouret & Clune: MAP-Elites (quality diversity)"),
        (2021, "Whitley, Yoder, Carpenter: FPGA intrinsic analog evolution resurrected (open-source platform)"),
        (2022, "Whitley, Yoder, Carpenter: analog circuits evolved intrinsically on FPGAs (Artificial Life)"),
        (2024, "Whitley: neuroevolution of dynamical networks with FPGA partial reconfiguration"),
        (2025, "Loyd, …, Whitley, Yoder: Bitstream Evolution, an open-source intrinsic EHW toolkit"),
        (2026, "this project: graphs written straight into iCE40 bitstreams, boards via iCEFARM"),
    ]
    fig, ax = plt.subplots(figsize=(8, 5.6), dpi=150)
    n = len(events)
    ax.plot([0, 0], [0.5, n + 0.3], color=MUTED, lw=1.5)
    for i, (year, text) in enumerate(events):
        y = n - i
        ax.plot(0, y, "o", color=ORANGE if year == 2026 else BLUE, ms=8, zorder=3)
        ax.text(-0.15, y, str(year), ha="right", va="center", fontsize=9.5, color=INK, fontweight="bold")
        ax.text(0.15, y, text, ha="left", va="center", fontsize=9, color=INK)
    ax.set_xlim(-1.2, 8)
    ax.set_ylim(0.4, n + 0.6)
    _clean(ax)
    ax.set_title(
        "Evolvable hardware: a few milestones (papers in this page's reading list)", fontsize=9.5, loc="left", color=INK
    )
    fig.tight_layout()
    _save(fig, "eh_timeline.png")


def layers():
    """Layers: up to 8 independent grids share the same tiles, one per logic cell; drawn as an exploded stack."""
    fig, (ax0, ax) = plt.subplots(1, 2, figsize=(10, 5.2), dpi=150, gridspec_kw={"width_ratios": [1, 2.6]})
    colors = [BLUE, ORANGE, GREEN]
    # left: one tile, as the chip has it: 8 logic cells side by side in one tile (flat, not stacked)
    _clean(ax0)
    ax0.add_patch(Rectangle((0, 0), 2.2, 8.6, fc=SURF, ec=INK2, lw=1.2))
    for k in range(8):
        c = colors[k] if k < 3 else "white"
        ax0.add_patch(Rectangle((0.3, 0.3 + k * 1.0), 1.6, 0.8, fc=c, ec=GRID, alpha=0.85 if k < 3 else 1))
        ax0.text(
            1.1,
            0.7 + k * 1.0,
            f"logic cell {k}",
            ha="center",
            va="center",
            fontsize=7.5,
            color="white" if k < 3 else INK2,
        )
    ax0.text(1.1, 9.0, "one logic tile", ha="center", fontsize=9, color=INK)
    ax0.set_xlim(-0.3, 2.5)
    ax0.set_ylim(-0.4, 9.6)
    ax0.set_aspect("equal")

    # right: three layers of a 4x4 grid, exploded upward (an oblique projection)
    _clean(ax)

    def proj(x, y, z):
        return x + 0.55 * y, 0.35 * y + 2.2 * z

    n = 4
    for z in range(3):
        corners = [proj(-0.5, -0.5, z), proj(n - 0.5, -0.5, z), proj(n - 0.5, n - 0.5, z), proj(-0.5, n - 0.5, z)]
        ax.add_patch(plt.Polygon(corners, fc=colors[z], alpha=0.10, ec=colors[z], lw=1.2))
        for x in range(n):
            for y in range(n):
                px, py = proj(x, y, z)
                if x < n - 1:
                    qx, qy = proj(x + 1, y, z)
                    ax.plot([px, qx], [py, qy], color=colors[z], lw=0.8, alpha=0.5)
                if y < n - 1:
                    qx, qy = proj(x, y + 1, z)
                    ax.plot([px, qx], [py, qy], color=colors[z], lw=0.8, alpha=0.5)
                ax.plot(px, py, "o", color=colors[z], ms=6, mec="white", mew=0.8, zorder=3)
        lx, ly = proj(n - 0.2, -0.5, z)
        ax.text(lx + 0.3, ly, f"layer {z}: logic cell {z} of every tile", fontsize=8.5, color=colors[z], va="center")
    for z in range(2):  # the same tile in every layer: a dashed line through tile (1, 1)
        ax.plot(*zip(proj(1, 1, z), proj(1, 1, z + 1)), color=INK2, lw=1, ls="--", zorder=2)
    tx, ty = proj(1, 1, 2)
    ax.annotate(
        "same tile, different logic cells:\nthe layers never connect",
        xy=(tx, ty + 0.1),
        xytext=(tx - 1.6, ty + 1.5),
        fontsize=8,
        color=INK,
        arrowprops={"arrowstyle": "-|>", "color": INK2},
    )
    ax.text(
        proj(1.5, 0, 0)[0],
        -1.3,
        "… up to 8 layers (logic cells 0–7) on the same tiles",
        ha="center",
        fontsize=8,
        color=INK2,
    )
    ax.set_xlim(-1.5, 9.5)
    ax.set_ylim(-1.7, 7.5)
    ax.set_aspect("equal")
    fig.suptitle(
        "Layers: the chip is flat, but each tile has 8 logic cells, so up to 8 separate grids can share the "
        "same tiles (drawn pulled apart)",
        fontsize=9.5,
        x=0.01,
        ha="left",
        color=INK,
    )
    fig.tight_layout()
    _save(fig, "layers.png")


if __name__ == "__main__":
    modes_layouts()
    zigzag_why()
    mode_examples()
    twoin_node()
    microbial_ring()
    map_elites()
    stream_timing()
    tone_segments()
    edge_windows()
    chip_floorplan()
    gray_code()
    settling()
    task_diagrams()
    balanced_accuracy()
    eh_timeline()
    layers()
