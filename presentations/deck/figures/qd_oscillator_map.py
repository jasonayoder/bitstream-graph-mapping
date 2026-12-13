"""Figure for the deck slide "qd-oscillator-map": the oscillation MAP-Elites archive of board I after validation.

The heat-map half of results/2026-12-10_qd_oscillation_boardI/archive_validated.png, redrawn larger for a slide and
with the ~3 MHz boundary marked. Cells: x = mean frequency (46 log bins of 0.1 decade, 1 kHz - 40 MHz), y = nodes
wired into the output (1-16); 591 of the 736 cells hold an elite. Colour = consistency of the cell's elite
(1 / (1 + spread / 0.01); 1 = perfectly steady): the RE-MEASURED value for the 388 validated elites (10 x 500 ms
windows), the training value for the others; a small arrow marks an elite that landed in another cell when
re-measured. Same logic as tools/analysis/plot_qd_archive.py.

Data: the run's archive from its checkpoint (runs/2026-12-10_qd-osc-boardI/checkpoint.pkl, not tracked in git) and
results/2026-12-10_qd_oscillation_boardI/validated.json. Journal 26.

Run: .venv312/bin/python presentations/deck/figures/qd_oscillator_map.py  (writes the PNG next to this file)
"""

import json
import os
import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
RUN = os.path.join(REPO, "runs", "2026-12-10_qd-osc-boardI")
VALIDATED = os.path.join(REPO, "results", "2026-12-10_qd_oscillation_boardI", "validated.json")
INK, BODY, MUTED, BG = "#14213D", "#3E4A5C", "#5F6878", "#FCFCFB"


def main():
    """Rebuild the archive grid, overlay the validation, draw it and save qd_oscillator_map.png (150 dpi)."""
    with open(os.path.join(RUN, "checkpoint.pkl"), "rb") as f:
        alg = pickle.load(f)["algorithm"]
    nf, nc = alg.dims
    (flo, fhi), (clo, chi) = alg.measure_ranges
    val = {tuple(v["cell"]): v for v in json.load(open(VALIDATED))["elites"]}
    grid = np.full((nc, nf), np.nan)
    moved = np.zeros((nc, nf), dtype=bool)
    for e in alg.elites():
        i = min(nf - 1, int((e["measures"][0] - flo) / (fhi - flo) * nf))
        j = min(nc - 1, int((e["measures"][1] - clo) / (chi - clo) * nc))
        v = val.get((i, j))
        if v is None:
            grid[j, i] = e["objective"]
        else:
            grid[j, i] = v["consistency"] if v["alive"] else 0.0
            moved[j, i] = v["alive"] and v["moved"]
    filled = int(np.isfinite(grid).sum())
    plt.rcParams.update({"font.size": 14, "axes.edgecolor": MUTED, "xtick.color": BODY, "ytick.color": BODY})
    fig, ax = plt.subplots(figsize=(7.4, 3.75), dpi=150, facecolor=BG)
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("#ECEAE3")
    im = ax.imshow(np.ma.masked_invalid(grid), origin="lower", aspect="auto", cmap=cmap, vmin=0, vmax=1,
                   extent=(flo, fhi, clo, chi), interpolation="nearest")  # fmt: skip
    for j in range(nc):
        for i in range(nf):
            if moved[j, i]:
                ax.text(flo + (i + 0.5) * (fhi - flo) / nf, clo + (j + 0.5) * (chi - clo) / nc, "→",
                        ha="center", va="center", fontsize=6, color="white", alpha=0.8)  # fmt: skip
    b = np.log10(3e6)
    ax.axvline(b, color="white", lw=2.2, ls=(0, (4, 2)))
    ax.text(b - 0.08, clo + 1.4, "← erratic below ≈ 3 MHz", ha="right", va="center", fontsize=13, color=INK)
    ax.text(b + 0.06, chi + 0.35, "reliable", ha="left", va="bottom", fontsize=13, color=INK)
    ax.set_xticks([3, 4, 5, 6, 7], ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    ax.set_yticks([1, 4, 8, 12, 16])
    ax.set_xlabel("mean frequency", color=BODY)
    ax.set_ylabel("nodes wired to output", color=BODY)
    ax.set_title(f"{filled} of {nf * nc} cells filled", fontsize=14, color=INK, loc="left")
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("consistency (re-measured)", color=BODY)
    cb.set_ticks([0, 0.5, 1])
    fig.tight_layout()
    out = os.path.join(HERE, "qd_oscillator_map.png")
    fig.savefig(out, dpi=150, facecolor=BG)
    print("wrote", out, "| cells", filled)


if __name__ == "__main__":
    main()
