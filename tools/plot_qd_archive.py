#!/usr/bin/env python3
"""Archive figure of an oscillation MAP-Elites run (no hardware, no AI agent).
  .venv312/bin/python tools/plot_qd_archive.py <run dir> <out.png> [--validated <validated.json>]
Left: the archive as a heat map, x = mean frequency (log10 bins: 0.1 decade = x1.26), y = nodes in the output cone,
colour = consistency of the cell's elite (1 = perfectly steady); empty cells grey. Right: coverage and QD score per
evaluation. With --validated (tools/validate_archive.py) the colours are the RE-MEASURED consistency and cells whose
elite no longer oscillates or moved to another cell are marked."""
import argparse
import json
import os
import pickle
import shutil
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))


def load_elites(run):
    tmp = tempfile.mkdtemp()
    shutil.copy(os.path.join(run, "checkpoint.pkl"), tmp)
    alg = pickle.load(open(os.path.join(tmp, "checkpoint.pkl"), "rb"))["algorithm"]
    return alg, alg.elites()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--validated")
    a = ap.parse_args()
    alg, el = load_elites(a.run)
    nf, nc = alg.dims
    (flo, fhi), (clo, chi) = alg.measure_ranges
    val = {}
    if a.validated:
        for v in json.load(open(a.validated))["elites"]:
            val[tuple(v["cell"])] = v
    grid = np.full((nc, nf), np.nan)
    mark = np.zeros((nc, nf), dtype=int)  # 1 = elite no longer alive when validated, 2 = moved cell
    for e in el:
        i = min(nf - 1, int((e["measures"][0] - flo) / (fhi - flo) * nf))
        j = min(nc - 1, int((e["measures"][1] - clo) / (chi - clo) * nc))
        v = val.get((i, j))
        if v is None:
            grid[j, i] = e["objective"]
        else:
            grid[j, i] = v["consistency"] if v["alive"] else 0.0
            mark[j, i] = 0 if v["alive"] and not v["moved"] else (1 if not v["alive"] else 2)
    gens = [json.loads(x) for x in open(os.path.join(a.run, "generations.jsonl"))]
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [2.3, 1]})
    ax = axs[0]
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("#eeede9")
    im = ax.imshow(np.ma.masked_invalid(grid), origin="lower", aspect="auto", cmap=cmap, vmin=0, vmax=1,
                   extent=(flo, fhi, clo, chi), interpolation="nearest")
    for j in range(nc):
        for i in range(nf):
            if mark[j, i]:
                ax.text(flo + (i + 0.5) * (fhi - flo) / nf, clo + (j + 0.5) * (chi - clo) / nc, "×" if mark[j, i] == 1 else "→",
                        ha="center", va="center", fontsize=7, color="white")
    ticks = [3, 4, 5, 6, 7]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    ax.set_yticks(range(1, nc + 1, 1))
    ax.set_xlabel("mean frequency (log bins, 0.1 decade)")
    ax.set_ylabel("nodes in the output cone")
    filled = int(np.isfinite(grid).sum())
    ax.set_title(f"{os.path.basename(a.run.rstrip('/'))}: {filled}/{nf * nc} cells, {gens[-1]['evaluations']} evaluations"
                 + (" (validated)" if val else ""), fontsize=10, loc="left")
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, label="consistency of the elite")
    ax = axs[1]
    ev = [g["evaluations"] for g in gens]
    ax.plot(ev, [g.get("elites", 0) / (nf * nc) for g in gens], color="#2a78d6", label="coverage")
    ax.set_xlabel("evaluations")
    ax.set_ylabel("coverage (fraction of cells)", color="#2a78d6")
    ax2 = ax.twinx()
    ax2.plot(ev, [g.get("qd_score", 0) for g in gens], color="#e07a1f", label="QD score")
    ax2.set_ylabel("QD score (sum of elite objectives)", color="#e07a1f")
    fig.tight_layout()
    fig.savefig(a.out, dpi=150)
    print("wrote", a.out, "| cells", filled)


if __name__ == "__main__":
    main()
