"""Figure for this result: best training fitness against evaluations for the five pulse-count runs on board I
(from each run's generations.jsonl). Fitness about 0.6 corresponds to a worst window within 3 % of the target
(the "solved" level). Run: python results/2026-12-10_pulsecount/make_figure.py"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, GREEN, TEXT, MUTED = "#2a78d6", "#eb6834", "#1baf7a", "#111111", "#555555"
RUNS = [  # (folder, label, colour, line style)
    ("2026-12-10_pc-10MHz-seedRun1", "10 MHz, from the run-1 circuit", GREEN, "-"),
    ("2026-12-10_pc-5MHz-random", "5 MHz, random start", ORANGE, "-"),
    ("2026-12-09_pc-1MHz-seedRep2", "1 MHz, from the replicate circuit", BLUE, "-"),
    ("2026-12-10_pc-1MHz-random", "1 MHz, random start", BLUE, (0, (4, 2))),
    ("2026-12-10_pc-1MHz-seedRun1", "1 MHz, from the run-1 circuit", BLUE, (0, (1, 1.5))),
]


def series(folder):
    """(evaluations, best fitness so far) per generation of one run."""
    xs, ys = [], []
    for line in open(os.path.join(HERE, folder, "generations.jsonl")):
        g = json.loads(line)
        xs.append(g["evaluations"])
        ys.append(g["best"])
    return xs, ys


def main():
    """One line per run, labelled directly at its end, with the solved level marked."""
    fig, ax = plt.subplots(figsize=(7.6, 4.2), dpi=150)
    for folder, label, color, ls in RUNS:
        xs, ys = series(folder)
        ax.plot(xs, ys, color=color, linestyle=ls, linewidth=2, label=label)
    ax.axhline(0.6, color="#888888", linewidth=1, linestyle=(0, (3, 3)))
    ax.text(30, 0.612, "≈ solved (worst window within 3 % of the target)", fontsize=8.5, color=MUTED)
    ax.set_xlim(0, 1550)
    ax.set_ylim(0, 0.7)
    ax.set_xlabel("evaluations", fontsize=9.5, color=MUTED)
    ax.set_ylabel("best training fitness", fontsize=9.5, color=MUTED)
    ax.set_title("Pulse count on board I: evolving a circuit that oscillates at a target frequency",
                 fontsize=10.5, loc="left", color=TEXT)  # fmt: skip
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)
    ax.legend(frameon=False, fontsize=8.5, loc="center right")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "pulsecount_runs.png"))
    print("wrote pulsecount_runs.png")


if __name__ == "__main__":
    main()
