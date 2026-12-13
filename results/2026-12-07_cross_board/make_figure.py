"""Figure for this result: the change of the evolved oscillator's edge rate caused by each knockout, on each of the
nine boards (from abl_<serial>/summary.csv), as a table of coloured cells (darker = larger slowdown).
Run: python results/2026-12-07_cross_board/make_figure.py"""

import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BOARDS = {  # letter -> serial (lab/yatima/boards.yaml)
    "A": "C47D0549D1C3DCA2", "B": "EFB54F1CAC02552B", "C": "0DD72323B12CBB01", "D": "776AD2A4E188A95A",
    "E": "34F650D6EEA51406", "F": "800CE6BD9F87C6F5", "G": "B6E59229BFBEB098", "H": "BD034A15C6F8EA5C",
    "I": "28D025075881B72E",
}  # fmt: skip
ROWS = [  # (knockout id, label)
    ("node_7_0_c0", "core node (7,0) → 0"),
    ("node_6_1_c0", "dead node (6,1) → 0"),
    ("conn_6_1_A", "dead (6,1): input A cut"),
    ("node_5_1_c1", "dead node (5,1) → 1"),
    ("node_6_1_c1", "dead node (6,1) → 1"),
    ("conn_6_0_B", "core (6,0): ignored input B cut"),
    ("node_5_0_c0", "dead node (5,0) → 0"),
    ("node_5_0_c1", "dead node (5,0) → 1"),
    ("conn_5_0_A", "dead (5,0): input A cut"),
    ("conn_6_1_B", "dead (6,1): input B cut"),
]
RAMP = LinearSegmentedColormap.from_list("blue", ["#f3f6fb", "#a9c6ee", "#2a78d6", "#0d3b7a"])


def load(serial):
    """{knockout id: relative change of the edge rate} for one board."""
    with open(os.path.join(HERE, f"abl_{serial}", "summary.csv")) as f:
        return {r["id"]: float(r["edges_per_ms_rel"]) for r in csv.DictReader(f)}


def main():
    """Draw the knockout × board table; colour = slowdown, capped at 45 % so that the 1 % effects stay visible."""
    data = {b: load(s) for b, s in BOARDS.items()}
    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=150)
    for i, (kid, _label) in enumerate(ROWS):
        for j, b in enumerate(BOARDS):
            v = 100 * data[b].get(kid, float("nan"))
            shade = min(max(-v, 0), 45) / 45
            ax.add_patch(plt.Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=RAMP(shade), lw=0))
            txt = "stops" if v <= -99.5 else f"{v:+.1f}"
            ax.text(j + 0.5, i + 0.5, txt, ha="center", va="center", fontsize=8,
                    color="white" if shade > 0.45 else "#111111")  # fmt: skip
    ax.set_xlim(0, len(BOARDS))
    ax.set_ylim(len(ROWS), 0)
    ax.set_xticks([j + 0.5 for j in range(len(BOARDS))], [f"board {b}" for b in BOARDS], fontsize=8.5)
    ax.set_yticks([i + 0.5 for i in range(len(ROWS))], [r[1] for r in ROWS], fontsize=8.5)
    ax.tick_params(length=0, colors="#333333")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Knockout effect on the oscillator's edge rate (%), same bitstreams on nine boards",
                 fontsize=10.5, loc="left", color="#111111")  # fmt: skip
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "cross_board_knockouts.png"))
    print("wrote cross_board_knockouts.png")


if __name__ == "__main__":
    main()
