#!/usr/bin/env python3
"""Figure of an evolved twoin circuit: grid of nodes, the output's structural cone, the functional core (inputs the
truth table really depends on), node functions.
    .venv312/bin/python tools/plot_twoin_circuit.py <run or results dir> <out.png> [title]"""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from bgm.config import load_config
from bgm.modes import get_mode
from bgm.recorder import hex_genome

INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#a9a8a3", "#e4e3df", "#fcfcfb"
CORE, DEAD, OUT = "#2a78d6", "#eb6834", "#1baf7a"


def depends(node_f, vals, i):
    """Does f (over (a, b), index a + 2b) depend on input i, given constant inputs fixed in vals (None = free)?"""
    rng = [[0, 1] if v is None else [v] for v in vals]
    for a in rng[0]:
        for b in rng[1]:
            x = [a, b]
            y = [a, b]
            x[i], y[i] = 0, 1
            if ((node_f >> (x[0] + 2 * x[1])) & 1) != ((node_f >> (y[0] + 2 * y[1])) & 1):
                return True
    return False


def describe(f, srcs, deps):
    used = [i for i in (0, 1) if deps[i]]
    if not used:
        val = (f >> 0) & 1 if srcs[0][0] != "const" else None
        consts = [s[1] if s[0] == "const" else 0 for s in srcs]
        return f"const {(f >> (consts[0] + 2 * consts[1])) & 1}" if val is None or True else ""
    if len(used) == 1:
        i = used[0]
        other = 1 - i
        c = srcs[other][1] if srcs[other][0] == "const" else 0
        lo = (f >> ((0 if i == 0 else c) + 2 * (c if i == 0 else 0))) & 1
        hi = (f >> ((1 if i == 0 else c) + 2 * (c if i == 0 else 1))) & 1
        return f"{'NOT' if (lo, hi) == (1, 0) else 'BUF'} {'AB'[i]}"
    names = {0b1000: "AND", 0b1110: "OR", 0b0110: "XOR", 0b1001: "XNOR", 0b0111: "NAND", 0b0001: "NOR",
             0b0010: "A AND ¬B", 0b0100: "B AND ¬A", 0b1101: "¬A OR B", 0b1011: "A OR ¬B"}
    return names.get(f, f"f={f:04b}")


def main():
    run, out = sys.argv[1], sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else run.rstrip("/").split("/")[-1]
    cfg = load_config(f"{run}/config.yaml")
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    g = hex_genome(json.load(open(f"{run}/best.json"))["genome"])
    nodes, outn = m.decode_nodes(g)
    ph = m.decode(g, clocked=cfg.clocked)
    cone = ph.reachable_from_outputs()
    info = {}
    for k, pn in ph.nodes.items():
        srcs = pn.inputs
        vals = [s[1] if s[0] == "const" else None for s in srcs]
        deps = [depends(pn.func, vals, i) and srcs[i][0] != "const" for i in (0, 1)]
        info[k] = (srcs, deps, describe(pn.func, srcs, deps))
    core, todo = set(), [outn]
    while todo:
        k = todo.pop()
        if k in core:
            continue
        core.add(k)
        srcs, deps, _ = info[k]
        todo += [srcs[i][1] for i in (0, 1) if deps[i] and srcs[i][0] == "node"]

    fig, ax = plt.subplots(figsize=(11.5, 7.6), dpi=200, facecolor=SURF)
    ax.set_facecolor(SURF)
    W, H = m.W, m.H
    for u in range(W):
        for v in range(H):
            k = (u, v)
            if k in core:
                fc, ec, lw = CORE, CORE, 0
            elif k in cone:
                fc, ec, lw = "#fde3d6", DEAD, 1.4
            else:
                fc, ec, lw = "#f1f0ec", GRID, 0.8
            ax.add_patch(FancyBboxPatch((u - 0.36, v - 0.36), 0.72, 0.72, boxstyle="round,pad=0,rounding_size=0.12",
                                        fc=fc, ec=ec, lw=lw, zorder=2))
            if k in cone:
                tc = "#ffffff" if k in core else INK
                ax.text(u, v + 0.12, info[k][2], ha="center", va="center", fontsize=6.6, color=tc, zorder=5,
                        fontweight="bold" if k in core else "normal")
                ax.text(u, v - 0.17, f"({u},{v})", ha="center", va="center", fontsize=5.4,
                        color="#e6eefb" if k in core else INK2, zorder=5)
    # edges of the structural cone
    for k in cone:
        srcs, deps, _ = info[k]
        for i in (0, 1):
            s = srcs[i]
            if s[0] != "node":
                continue
            j = s[1]
            functional = deps[i]
            color = CORE if (functional and k in core and j in core) else (DEAD if functional else MUTED)
            style = "-" if functional else (0, (3, 2))
            if j == k:  # own-output feedback
                ax.add_patch(FancyArrowPatch((k[0] - 0.2, k[1] + 0.36), (k[0] + 0.2, k[1] + 0.36),
                                             connectionstyle="arc3,rad=-1.6", arrowstyle="-|>", mutation_scale=8,
                                             color=color, lw=1.4, ls=style, zorder=4))
                continue
            off = 0.06 if i == 0 else -0.06
            dx, dy = k[0] - j[0], k[1] - j[1]
            p0 = (j[0] + 0.38 * dx + off * dy, j[1] + 0.38 * dy + off * dx)
            p1 = (k[0] - 0.38 * dx + off * dy, k[1] - 0.38 * dy + off * dx)
            ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=9, color=color,
                                         lw=2.0 if color == CORE else 1.3, ls=style, zorder=3))
    # output to pin 27
    ax.annotate("", xy=(outn[0], -0.95), xytext=(outn[0], outn[1] - 0.37),
                arrowprops=dict(arrowstyle="-|>", color=OUT, lw=2), zorder=6)
    ax.text(outn[0], -1.18, "pin 27 → ADC1", ha="center", va="center", fontsize=8, color=OUT, fontweight="bold")
    ax.set_xlim(-0.8, W - 0.2)
    ax.set_ylim(-1.35, H - 0.2)
    ax.set_aspect("equal")
    ax.set_xticks(range(W))
    ax.set_yticks(range(H))
    ax.tick_params(colors=INK2, labelsize=7, length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("u (column)", color=INK2, fontsize=8)
    ax.set_ylabel("v (row; N = up)", color=INK2, fontsize=8)
    ax.set_title(title, loc="left", color=INK, fontsize=10)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    leg = [Patch(fc=CORE, ec=CORE, label="functional core (output depends on it)"),
           Patch(fc="#fde3d6", ec=DEAD, label="in the output's cone, no effect on the output"),
           Patch(fc="#f1f0ec", ec=GRID, label="not connected to the output"),
           Line2D([], [], color=CORE, lw=2, label="input used by the core"),
           Line2D([], [], color=DEAD, lw=1.3, label="input used (dead branch)"),
           Line2D([], [], color=MUTED, lw=1.3, ls=(0, (3, 2)), label="wired but ignored by the truth table")]
    lg = ax.legend(handles=leg, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, fontsize=8)
    for t in lg.get_texts():
        t.set_color(INK)
    ax.text(1.03, 0.55, "\n".join([f"Clocked: {cfg.clocked}   inputs: {'none' if m.no_input else 'pin 26'}",
                                      f"Output node {outn}  ->  pin 27",
                                      f"Structural cone: {len(cone)} nodes",
                                      f"Functional core: {len(core)} nodes"]),
            fontsize=8, color=INK2, va="top", transform=ax.transAxes)
    fig.subplots_adjust(left=0.06, right=0.66, top=0.93, bottom=0.08)
    fig.savefig(out, facecolor=SURF)
    print(out, "core", sorted(core), "cone", len(cone))


if __name__ == "__main__":
    main()
