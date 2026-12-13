#!/usr/bin/env python3
"""Figures for knockout / ablation studies (no hardware, no AI agent).

  python tools/analysis/plot_ablation_maps.py --ablation runs/ablation_varmax_rep2 \
      --cross runs/cross_rep2 --interleaved runs/interleaved_rep2_boardI --out results/DIR

  1 matrix.png   boards x knockouts, colour = change of the digital edge rate (symmetric log scale, red = faster);
                 cells inside the board's noise floor are hatched (floor = largest |change| of a sham on that board,
                 or for the interleaved board the 95 % band of orig_a vs orig_b); column on the right = baseline sd.
  2 fabric.png   the 8 x 8 fabric of the evolved circuit: class of every node (core / dead / unconnected), and the
                 effect of every knocked-out node (interleaved design if given, else the ablation confirmation).
  3 drift.png    interleaved run: edge rate of the two original conditions per round with die temperature, and the
                 paired per-round effect of each knockout (drift cancels in the pairing).
Same colour scale and same hatching rule in all figures.
"""

import argparse
import glob
import json
import os
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import SymLogNorm

INK, MUTED = "#0b0b0b", "#6b6a66"
CLS = {"core": "#2a78d6", "dead": "#eb6834", "unconnected": "#d9d8d3"}
NORM = SymLogNorm(linthresh=0.1, linscale=0.6, vmin=-1.0, vmax=10.0)
CMAP = plt.get_cmap("RdBu_r")


def rel_text(d):
    return f"{100 * d:+.0f}%" if abs(d) < 10 else f"{d + 1:.0f}×"


def read_rows(path):
    return [json.loads(x) for x in open(path)] if os.path.exists(path) else []


# --------------------------------------------------------------------------------------------- data
def block_effects(root):
    """cross-board / ablation dirs with measurements.jsonl in ko/post blocks -> {board: {item: rel}}, floors, baseline cv."""
    out, floor, cv = {}, {}, {}
    for d in sorted(glob.glob(os.path.join(root, "abl_*"))):
        rows = read_rows(os.path.join(d, "measurements.jsonl"))
        if not rows:
            continue
        board = rows[0]["serial"]
        by = defaultdict(lambda: defaultdict(list))
        for r in rows:
            by[r["item"]][r["block"]].append(r["edges_per_ms"])
        eff = {}
        for it, b in by.items():
            if b["ko"] and b["post"] and np.mean(b["post"]) > 0:
                eff[it] = float(np.mean(b["ko"]) / np.mean(b["post"]) - 1)
        base = np.array(by["baseline"]["base"])
        out[board] = eff
        sh = [abs(v) for k, v in eff.items() if k.startswith("sham")]
        floor[board] = max(sh) if sh else float("nan")
        cv[board] = float(base.std() / base.mean()) if len(base) and base.mean() > 0 else float("nan")
    return out, floor, cv


def interleaved_effects(d):
    """-> {item: (effect, lo, hi, p)}, null band (relative), baseline cv, serial"""
    a = json.load(open(os.path.join(d, "analysis.json")))
    m = a["metrics"]["edges_per_ms"]
    items = {k: (v["effect"], v["ci"][0], v["ci"][1], v["p"]) for k, v in m["items"].items()}
    rows = read_rows(os.path.join(d, "measurements.jsonl"))
    orig = np.array([r["edges_per_ms"] for r in rows if r["cond"] in ("orig_a", "orig_b")])
    return items, float(np.exp(m["null_band95_log"]) - 1), float(orig.std() / orig.mean()), a["serial"]


def short(item):
    p = item.split("_")
    if p[0] == "node":
        return f"({p[1]},{p[2]}) = {p[3][1]}"
    if p[0] == "pair":
        return f"(4,4)+(5,6) = {p[1][1]}"
    if p[0] == "conn":
        return f"({p[1]},{p[2]}) {p[3]} cut"
    return item


def item_class(item, plan_items):
    if item.startswith("pair"):
        return "unconnected"
    it = plan_items.get(item)
    return it["cls"] if it else "?"


# --------------------------------------------------------------------------------------------- figures
def fig_matrix(args, out):
    cross, floor, cv = block_effects(args.cross) if args.cross else ({}, {}, {})
    ilvs = {}
    for d in args.interleaved or []:
        e = interleaved_effects(d)
        ilvs[e[3]] = e
    plan_items = {}
    if args.ablation:
        plan_items = {i["id"]: i for i in json.load(open(os.path.join(args.ablation, "screen", "plan.json")))["items"]}
        for i in json.load(open(os.path.join(args.ablation, "confirm", "plan.json")))["items"]:
            plan_items.setdefault(i["id"], i)
    items = sorted({k for e in cross.values() for k in e if not k.startswith("sham")} | {k for e in ilvs.values() for k in e[0]},
                   key=lambda k: (["core", "dead", "unconnected", "?"].index(item_class(k, plan_items)), k))
    boards = list(dict.fromkeys(list(cross) + list(ilvs)))
    cvs = dict(cv)
    for b, e in ilvs.items():
        cvs[b] = e[2]
    boards.sort(key=lambda b: cvs.get(b, 9))
    z = np.full((len(boards), len(items)), np.nan)
    hatch = np.zeros_like(z, dtype=bool)
    for i, b in enumerate(boards):
        for j, it in enumerate(items):
            if b in ilvs and it in ilvs[b][0]:
                z[i, j] = ilvs[b][0][it][0]
                hatch[i, j] = ilvs[b][0][it][3] >= 0.01 or (ilvs[b][0][it][1] < 0 < ilvs[b][0][it][2])
            elif b in cross and it in cross[b]:
                z[i, j] = cross[b][it]
                hatch[i, j] = abs(z[i, j]) < (floor[b] if np.isfinite(floor[b]) else 0.0)
    fig, ax = plt.subplots(figsize=(1.0 + 1.05 * len(items) + 1.6, 1.4 + 0.55 * len(boards)))
    ax.imshow(np.where(np.isnan(z), 0, z), cmap=CMAP, norm=NORM, aspect="auto")
    for i in range(len(boards)):
        for j in range(len(items)):
            if np.isnan(z[i, j]):
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color="#f0efeb", zorder=2))
                continue
            if hatch[i, j]:
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, hatch="///", edgecolor="#ffffff", lw=0, zorder=2, alpha=0.7))
            ax.text(j, i, rel_text(z[i, j]), ha="center", va="center", fontsize=8, color=INK, zorder=3,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.65))
    ax.set_xticks(range(len(items)))
    ax.set_xticklabels([short(k) for k in items], rotation=40, ha="right", fontsize=8)
    ax.set_yticks(range(len(boards)))
    ax.set_yticklabels([f"{b[:4]}{' ◆' if b in ilvs else ''}  (sd {100 * cvs.get(b, np.nan):.0f}%)" for b in boards], fontsize=8)
    # class bar above the columns
    for j, k in enumerate(items):
        ax.add_patch(plt.Rectangle((j - 0.5, -0.95), 1, 0.35, color=CLS.get(item_class(k, plan_items), "#999"), clip_on=False))
    ax.set_xlim(-0.5, len(items) - 0.5)
    ax.set_ylim(len(boards) - 0.5, -0.5)
    ax.set_title("Knockout effect on the digital edge rate (hatched = not distinguishable from zero / the noise floor; ◆ = interleaved design)", fontsize=9, loc="left", pad=22)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=NORM, cmap=CMAP), ax=ax, fraction=0.035, pad=0.02)
    cb.set_ticks([-1, -0.5, 0, 0.5, 2, 10])
    cb.set_ticklabels(["−100%", "−50%", "0", "+50%", "×3", "×11"])
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in CLS.values()]
    ax.legend(handles, list(CLS), loc="upper left", bbox_to_anchor=(0, -0.12), ncol=3, fontsize=8, frameon=False, title="class (top bar)", title_fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "matrix.png"), dpi=150)
    plt.close(fig)


def fig_fabric(args, out):
    plan = {i["id"]: i for i in json.load(open(os.path.join(args.ablation, "screen", "plan.json")))["items"]}
    node_cls = {}
    for it in plan.values():
        if it.get("node") and it["cls"] in CLS:
            node_cls[tuple(it["node"])] = it["cls"]
    for it in plan.values():
        if it["kind"] == "group":
            for n in it["nodes"]:
                node_cls.setdefault(tuple(n), "unconnected")
    cleared = set()
    for it in plan.values():
        if it["kind"] == "group" and it.get("decision") == "cleared":
            cleared |= {tuple(n) for n in it["nodes"]}
    eff = {}
    if args.interleaved:
        items = interleaved_effects(args.interleaved[0])[0]
        src = "interleaved design"
    else:
        items, src = {}, "ablation confirmation"
    for k, v in items.items():
        p = k.split("_")
        if p[0] == "node":
            eff.setdefault((int(p[1]), int(p[2])), {})[p[3]] = v[0]
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 5.2), sharey=True)
    for ax, lvl in zip(axs, ("c0", "c1")):
        for u in range(8):
            for v in range(8):
                c = node_cls.get((u, v))
                e = eff.get((u, v), {}).get(lvl)
                if e is not None:
                    fc, al = CMAP(NORM(e)), 1.0
                else:
                    fc, al = {"core": (CLS["core"], 0.3), "dead": (CLS["dead"], 0.4), "unconnected": ("#d9d8d3", 0.6)}.get(c, ("white", 1.0))
                ec = CLS["core"] if c == "core" else "#c9c8c3"
                ax.add_patch(plt.Rectangle((u - 0.42, v - 0.42), 0.84, 0.84, fc=fc, ec=ec, lw=2.0 if c == "core" else 0.8, alpha=al))
                if e is None and (u, v) in cleared:
                    ax.plot(u, v, "o", ms=3, color=MUTED)
                if e is not None:
                    ax.text(u, v, rel_text(e), ha="center", va="center", fontsize=8, color=INK,
                            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.65))
        ax.set_xlim(-0.6, 7.6)
        ax.set_ylim(-0.6, 7.6)
        ax.set_aspect("equal")
        ax.set_xticks(range(8))
        ax.set_yticks(range(8))
        ax.set_xlabel("u (column)")
        ax.set_title(f"node knocked out to constant {lvl[1]}", fontsize=10, loc="left")
    axs[0].set_ylabel("v (row)")
    fig.suptitle(f"Fabric of the evolved circuit: class and measured effect on the edge rate ({src})", fontsize=10, x=0.01, ha="left")
    fig.text(0.01, 0.01, "blue frame/tint = core, orange tint = dead, grey = unconnected; dot = cleared by a group test; white = not measured singly",
             fontsize=8, color=MUTED)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=NORM, cmap=CMAP), ax=axs, fraction=0.025, pad=0.02)
    cb.set_ticks([-1, -0.5, 0, 0.5, 2, 10])
    cb.set_ticklabels(["−100%", "−50%", "0", "+50%", "×3", "×11"])
    fig.savefig(os.path.join(out, "fabric.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_drift(args, out):
    rows = read_rows(os.path.join(args.interleaved[0], "measurements.jsonl"))
    conds = json.load(open(os.path.join(args.interleaved[0], "plan.json")))["conditions"]
    rounds = sorted({r["round"] for r in rows})
    by = defaultdict(dict)
    for r in rows:
        by[r["round"]][r["cond"]] = r
    full = [rd for rd in rounds if all(c in by[rd] for c in conds)]
    oa = np.array([by[rd]["orig_a"]["edges_per_ms"] for rd in full]) / 1000
    ob = np.array([by[rd]["orig_b"]["edges_per_ms"] for rd in full]) / 1000
    temp = np.array([np.nanmean([by[rd][c].get("temp_c", np.nan) for c in conds]) for rd in full])
    fig, axs = plt.subplots(3, 1, figsize=(10, 8.4), sharex=True, gridspec_kw={"height_ratios": [2, 1, 2.2]})
    axs[0].plot(full, oa, ".-", ms=3, lw=0.8, label="orig_a", color="#2a78d6")
    axs[0].plot(full, ob, ".-", ms=3, lw=0.8, label="orig_b", color="#1baf7a")
    axs[0].set_ylabel("edge rate (MHz)")
    axs[0].legend(frameon=False, fontsize=8, ncol=2)
    axs[0].set_title("Drift of the original circuit (same bitstream, two slots per round)", fontsize=10, loc="left")
    # HISTORICAL DATA ONLY: the die-temperature sensor is contaminated by FPGA activity (journal 25, VarMax replicate, section CORRECTION); new runs
    # no longer record it, and this panel is then empty. Do not interpret it as a temperature.
    axs[1].plot(full, temp, color="#aaaaaa", lw=1)
    axs[1].set_ylabel("sensor (°C)\ncontaminated", fontsize=8)
    if not np.isfinite(temp).any():
        axs[1].text(0.5, 0.5, "die temperature not recorded (sensor contaminated by FPGA activity)", transform=axs[1].transAxes, ha="center", va="center", fontsize=8, color="#6b6a66")
    ko = [c for c in conds if c not in ("orig_a", "orig_b")]
    z = np.full((len(ko), len(full)), np.nan)
    for i, c in enumerate(ko):
        for j, rd in enumerate(full):
            ref = np.sqrt(by[rd]["orig_a"]["edges_per_ms"] * by[rd]["orig_b"]["edges_per_ms"])
            v = by[rd][c]["edges_per_ms"]
            if ref > 0 and v > 0:
                z[i, j] = v / ref - 1
    axs[2].imshow(np.where(np.isnan(z), 0, z), cmap=CMAP, norm=NORM, aspect="auto", extent=(full[0] - 0.5, full[-1] + 0.5, len(ko) - 0.5, -0.5))
    axs[2].set_yticks(range(len(ko)))
    axs[2].set_yticklabels([short(c) for c in ko], fontsize=8)
    axs[2].set_xlabel("round")
    axs[2].set_title("Per-round paired effect of each knockout (vs the geometric mean of the two originals of that round)", fontsize=10, loc="left")
    fig.colorbar(plt.cm.ScalarMappable(norm=NORM, cmap=CMAP), ax=axs, fraction=0.02, pad=0.02, ticks=[-1, -0.5, 0, 0.5, 2, 10]).ax.set_yticklabels(["−100%", "−50%", "0", "+50%", "×3", "×11"])
    fig.savefig(os.path.join(out, "drift.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ablation", help="ablation 'auto' output dir (screen/, confirm/) for classes")
    ap.add_argument("--cross", help="cross-board dir with abl_<serial>/ subdirs")
    ap.add_argument("--interleaved", nargs="+", help="interleaved run dir(s) (analysis.json from `interleaved.py analyze`); matrix uses all, fabric/drift the first")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    fig_matrix(args, args.out)
    if args.ablation:
        fig_fabric(args, args.out)
    if args.interleaved:
        fig_drift(args, args.out)
    print("wrote", sorted(os.listdir(args.out)))


if __name__ == "__main__":
    sys.exit(main())
