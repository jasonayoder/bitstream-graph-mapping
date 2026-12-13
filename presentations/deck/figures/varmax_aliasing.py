"""Figure for the deck slide "varmax-input-free": why the VarMax fitness is partly an aliasing artefact.

Data: results/2026-12-06_proxy_varmax/calib.json — 45 known rail-to-rail square waves (1.5 kHz to 24 MHz, clocked
counter bits on board I), each read by the analog path the VarMax fitness uses (mean |difference| of consecutive ADC
samples at 10 kS/s, ``var10k``, in counts; fitness = counts / 4095; the repeats of each frequency are
averaged, as in the study's own report). Every one of these signals has the same full
swing, yet the "fitness" jumps between about 0 and 1 depending on how the frequency aliases against the sampling rate,
and reads almost nothing above about 500 kHz. (Journal 24, part B.)

Run: .venv312/bin/python presentations/deck/figures/varmax_aliasing.py  (writes the PNG next to this file)
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DATA = os.path.join(REPO, "results", "2026-12-06_proxy_varmax", "calib.json")
INK, BODY, MUTED, GRID = "#14213D", "#3E4A5C", "#5F6878", "#E4E1D8"
ORANGE, BG = "#EB6834", "#FCFCFB"


def main():
    """Plot the VarMax fitness of each calibration square wave against its frequency; save varmax_aliasing.png."""
    rows = [r for r in json.load(open(DATA)) if r["freq_hz"] > 0]  # the two constants have freq_hz 0
    f = sorted({r["freq_hz"] for r in rows})  # 45 frequencies; repeats averaged, as in the study's report
    fit = [sum(r["var10k"] for r in rows if r["freq_hz"] == x) / sum(1 for r in rows if r["freq_hz"] == x) / 4095 for x in f]
    plt.rcParams.update({"font.size": 14, "axes.edgecolor": MUTED, "xtick.color": BODY, "ytick.color": BODY})
    fig, ax = plt.subplots(figsize=(7.4, 3.75), dpi=150, facecolor=BG)
    ax.set_facecolor(BG)
    ax.plot(f, fit, color=ORANGE, lw=2, marker="o", ms=6, mec=BG, mew=1.2)
    ax.set_xscale("log")
    ax.set_ylim(-0.03, 1.08)
    ax.set_yticks([0, 0.5, 1.0])
    ax.grid(axis="y", color=GRID, lw=1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xticks([1e3, 1e4, 1e5, 1e6, 1e7], ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    ax.set_xlabel("frequency of a full-swing square wave", color=BODY)
    ax.set_ylabel("VarMax fitness", color=BODY)
    ax.text(1.2e6, 0.62, "same full swing everywhere,\nyet the fitness jumps\nbetween 0 and 1;\n≈ 0 above 500 kHz",
            fontsize=13, color=BODY, va="center", linespacing=1.3)  # fmt: skip
    ax.set_title(f"{len(f)} known square waves on board I, ADC at 10 kS/s", fontsize=14, color=INK, loc="left")
    fig.tight_layout()
    out = os.path.join(HERE, "varmax_aliasing.png")
    fig.savefig(out, dpi=150, facecolor=BG)
    print("wrote", out)


if __name__ == "__main__":
    main()
