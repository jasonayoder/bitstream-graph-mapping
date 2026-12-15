"""Figure for the deck slide "node-probe": the same node of an evolved analog circuit, read two ways, and what the
reading wire does to the circuit (WORKLOG item 18, journal 32).

One row of six panels, three per circuit (VarMax run 1, the ring oscillator; the replicate), each a 4×4 crop of the
8×8 fabric around the output's cone, drawn at the slide's wide-figure aspect (1664 × 520 px) so that cell labels are
at least 24 px on the slide: (1) the node's edge rate when the output is moved there (pin gene, ADC firmware);
(2) the same node read through an extra wire to pin 18 with the output unchanged (edge counter); (3) that wire's
effect on the evolved output's edge rate (%, analog firmware; diverging, grey at 0). Data:
results/2026-12-15_node_probe_varmax/{run1,rep2}/ (the study's own folders), read with tools/studies/node_probe.py's
helpers. Palette from deck/project/deck.css.

Run: .venv312/bin/python presentations/deck/figures/node_probe_slide.py  (writes node_probe_slide.png here)
"""

from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "tools", "studies"))
import node_probe  # noqa: E402

RES = os.path.join(REPO, "results", "2026-12-15_node_probe_varmax")
INK, BODY, MUTED, SURF, GRID = "#14213D", "#3E4A5C", "#5F6878", "#ECE8DD", "#D9D3C4"
SEQ = LinearSegmentedColormap.from_list("seq", ["#DCE8F7", "#2A78D6", "#0B3A75"])
DIV = LinearSegmentedColormap.from_list("div", ["#B84A17", "#F4F3F0", "#2A78D6"])
ROWS = (("run1", "Run 1 — ring oscillator", (4, 0)), ("rep2", "Replicate", (4, 2)))  # folder, label, crop origin


def values(folder):
    """(moved, tapped, effect, output node, sham limit %) from one study folder."""
    from bgm.analysis.ablation import analyze

    v = json.load(open(os.path.join(folder, "variants.json")))
    rows = [json.loads(x) for x in open(os.path.join(folder, "analog", "measurements.jsonl"))]
    rows_d = [json.loads(x) for x in open(os.path.join(folder, "digital", "measurements.jsonl"))]
    res_a = analyze(rows)
    by = {it["item"]: it for it in res_a["items"]}
    outn = tuple(v["output_node"])
    moved = {outn: node_probe._stats(rows, "baseline", "base", "edges_per_ms")[0]}
    tapped, effect = {}, {}
    for it in v["items"]:
        n = tuple(it["node"])
        if it["kind"] == "move":
            moved[n] = node_probe._stats(rows, it["id"], "ko", "edges_per_ms")[0]
        elif it["kind"] == "tap":
            tapped[n] = node_probe._stats(rows_d, it["id"], "ko", "e18_per_ms")[0]
            effect[n] = 100 * by[it["id"]]["edges_per_ms"]["rel"]
    return moved, tapped, effect, outn, 100 * node_probe.ablation.sham_floor(res_a)["edges_per_ms"]


def main() -> int:
    """Draw the six panels in one row."""
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig, axes = plt.subplots(1, 6, figsize=(16, 4.3), dpi=150)
    titles = ("drives the pin", "extra wire", "wire's effect")
    for g, (folder, label, (x0, y0)) in enumerate(ROWS):
        moved, tapped, effect, outn, sham = values(os.path.join(RES, folder))
        vmax = max(list(moved.values()) + list(tapped.values()))
        lim = max(1.0, max(abs(x) for x in effect.values()))
        for k, vals in enumerate((moved, tapped, effect)):
            ax = axes[3 * g + k]
            norm = TwoSlopeNorm(0, -lim, lim) if k == 2 else None
            for u in range(4):
                for w in range(4):
                    ax.add_patch(Rectangle((u, w), 0.94, 0.94, fc=SURF, ec=GRID, lw=0.8))
            for (u, w), val in vals.items():
                if not (x0 <= u < x0 + 4 and y0 <= w < y0 + 4):
                    continue  # the far control lies outside the crop (it is in the results figure)
                f = norm(val) if norm else val / vmax
                ax.add_patch(Rectangle((u - x0, w - y0), 0.94, 0.94, fc=(DIV if norm else SEQ)(f), ec="white", lw=1.2))
                if norm:  # one decimal where all effects are small (run 1), whole percent otherwise
                    txt = f"{val:+.1f}" if lim < 5 else f"{val:+.0f}"
                else:
                    txt = "0" if val < 50 else f"{val / 1000:.0f}k"
                light = f > 0.55 if norm is None else (f < 0.2 or f > 0.8)
                ax.text(u - x0 + 0.47, w - y0 + 0.47, txt, ha="center", va="center", fontsize=17, fontweight="bold",
                        color="white" if light else INK)  # fmt: skip
            ox, oy = outn
            ax.add_patch(Rectangle((ox - x0, oy - y0), 0.94, 0.94, fill=False, ec=INK, lw=3.5))
            ax.set_xlim(-0.05, 4)
            ax.set_ylim(-0.05, 4)
            ax.set_aspect("equal")
            ax.axis("off")
            t = titles[k] + (f" (%)\ndrift ±{sham:.1f} %" if k == 2 else "\nedges per ms")
            ax.set_title(t, fontsize=16, color=INK if k < 2 else BODY)
        fig.text(0.255 + 0.5 * g, 0.93, label, ha="center", fontsize=19, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.9), w_pad=0.3)
    out = os.path.join(HERE, "node_probe_slide.png")
    fig.savefig(out, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.05)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
