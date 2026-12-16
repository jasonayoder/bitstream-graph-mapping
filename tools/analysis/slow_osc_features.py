#!/usr/bin/env python3
"""Which genome features go with SLOW free-running oscillators? Offline analysis of hardware evaluations (no boards).

    .venv312/bin/python tools/analysis/slow_osc_features.py <out folder> <run folder> [<run folder> ...]

Why (WORKLOG item 19): random circuits of the clockless 8×8 fabric almost all oscillate at several MHz, so a map of
slow oscillators stays empty unless the search is steered. Before choosing how to bias the starting population, this
looks at circuits already measured on the boards (e.g. the 1-hour pilot, ~27,000 evaluations): for every live circuit
it decodes the genome and relates its frequency to structural features that can be computed WITHOUT a board — the
loop-tangle size (largest strongly connected component of the output's cone), the cone size, the number of nodes that
read their own output, the number of nodes whose function inverts, the share of 1 bits in the genome — and to the
board. Writes ``features.csv`` (one row per live evaluation), ``report.md`` (rank correlations, frequency by tangle
size, by board) and ``features.png``."""

from __future__ import annotations

import csv
import json
import math
import os
import statistics
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def board_letters() -> dict:
    """Last six characters of each board's serial -> its letter (lab/yatima/boards.yaml)."""
    b = yaml.safe_load(open(os.path.join(ROOT, "lab", "yatima", "boards.yaml")))
    b = b.get("boards", b)
    return {v["serial"][-6:]: k for k, v in b.items() if isinstance(v, dict) and "serial" in v}


def features(ph) -> dict:
    """Structural features of one decoded circuit (no hardware needed)."""
    from bgm.descriptors.registry import largest_loop_tangle

    cone = ph.reachable_from_outputs()
    own = sum(1 for k in cone if any(s == ("node", k) for s in ph.nodes[k].inputs))
    inv = 0
    for k in cone:  # a 2-input node "inverts" if its output is 1 for both inputs 0 (func bit 0 set)
        inv += ph.nodes[k].func & 1
    return {"tangle": largest_loop_tangle(ph), "cone": len(cone), "self_loops": own, "inverting": inv}


def spearman(x, y) -> float:
    """Spearman rank correlation (average ranks for ties)."""

    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r

    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def main() -> int:
    """Decode every live evaluation of the given runs, compute features, write the report and the figure."""
    from bgm.config import load_config
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome

    out, runs = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    letters = board_letters()
    rows = []
    for run in runs:
        cfg = load_config(os.path.join(run, "config.yaml"))
        m = get_mode(cfg.mode.name, **cfg.mode.params)
        board = letters.get(run.rstrip("/")[-6:], run[-6:])
        for line in open(os.path.join(run, "evaluations.jsonl")):
            e = json.loads(line)
            f = (e.get("metrics") or {}).get("f_mean_hz") or 0
            if f < 1000 or not (e.get("metrics") or {}).get("alive"):
                continue
            g = hex_genome(e["genome"])
            ft = features(m.decode(g, clocked=False))
            rows.append({"board": board, "f_hz": f, "log_f": math.log10(f), "ones": sum(g) / len(g), **ft})
    with open(os.path.join(out, "features.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    lines = [f"# Genome features of slow oscillators ({len(rows):,} live evaluations, {len(runs)} runs)", "",
             "Spearman rank correlation with log10 frequency (negative = more of it goes with SLOWER circuits):", "",
             "| Feature | ρ |", "|---|---|"]  # fmt: skip
    for k in ("tangle", "cone", "self_loops", "inverting", "ones"):
        lines.append(f"| {k} | {spearman([r[k] for r in rows], [r['log_f'] for r in rows]):+.2f} |")
    lines += ["", "**Median frequency by loop-tangle size:**", "", "| Tangle (nodes) | Circuits | Median f | Slowest |",
              "|---|---|---|---|"]  # fmt: skip
    for lo, hi in ((0, 0), (1, 1), (2, 2), (3, 4), (5, 8), (9, 16), (17, 32), (33, 64)):
        fs = [r["f_hz"] for r in rows if lo <= r["tangle"] <= hi]
        if fs:
            med_f, slowest = statistics.median(fs) / 1e6, min(fs) / 1e3
            lines.append(f"| {lo}–{hi} | {len(fs):,} | {med_f:.2f} MHz | {slowest:,.0f} kHz |")
    lines += ["", "**By board:**", "", "| Board | Circuits | Median f | Slowest | Share below 1 MHz |",
              "|---|---|---|---|---|"]  # fmt: skip
    for b in sorted({r["board"] for r in rows}):
        fs = [r["f_hz"] for r in rows if r["board"] == b]
        lines.append(f"| {b} | {len(fs):,} | {statistics.median(fs) / 1e6:.2f} MHz | {min(fs) / 1e3:,.0f} kHz | "
                     f"{100 * sum(f < 1e6 for f in fs) / len(fs):.1f} % |")  # fmt: skip
    open(os.path.join(out, "report.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), dpi=150)
        panels = (
            (axes[0], "tangle", "loop-tangle size (nodes)"),
            (axes[1], "self_loops", "nodes reading their own output"),
        )
        for ax, key, label in panels:
            xs = [r[key] for r in rows]
            ax.scatter(xs, [r["f_hz"] for r in rows], s=3, alpha=0.15, color="#2A78D6", lw=0)
            ax.set_yscale("log")
            ax.set_xlabel(label)
            ax.set_ylabel("frequency (Hz)")
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
        fig.tight_layout()
        fig.savefig(os.path.join(out, "features.png"))
    except ImportError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
