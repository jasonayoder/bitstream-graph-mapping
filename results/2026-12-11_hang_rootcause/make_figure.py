"""Figure for this result: in the exact-length tests, how often the upload AFTER a result line of a given length hung,
for the original firmware (tone3) and the three variants (tone4b: blocking ready line; tone4r: FPGA held in reset;
tone4s: the fix, no USB burst ends on a full packet). Counts come from the lengths_*.events.jsonl files here, with
the same rule as tools/debugging/hang_repro.py report (a worker restart breaks the chain of predecessors).
Run: python results/2026-12-11_hang_rootcause/make_figure.py"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CRITICAL = {628, 756, 884}  # L ≡ 116 (mod 128): the burst ends in the middle of a 128-byte host buffer
RUNS = [("tone3", "tone3\n(original)"), ("tone4b", "tone4b\nblocking ready line"),
        ("tone4r", "tone4r\nFPGA held in reset"), ("tone4s", "tone4s\nthe fix")]  # fmt: skip
BLUE, ORANGE, TEXT, MUTED = "#2a78d6", "#eb6834", "#111111", "#555555"


def after_counts(path):
    """{line length: [uploads that followed, hangs among them]} for one exact-length session."""
    out, prev = {}, None
    for line in open(path):
        e = json.loads(line)
        if e.get("event") in ("worker_restart", "session"):
            prev = None
        if e.get("event") != "eval":
            continue
        if prev is not None:
            d = out.setdefault(prev, [0, 0])
            d[0] += 1
            d[1] += e["status"] == "HANG"
        prev = int(e["stim"][1:]) if e["status"] == "ok" else None
    return out


def main():
    """Two bars per firmware: hang rate after a critical-length line and after any other length."""
    fig, ax = plt.subplots(figsize=(7.6, 4.0), dpi=150)
    w = 0.36
    for i, (key, _label) in enumerate(RUNS):
        c = after_counts(os.path.join(HERE, f"lengths_{key}.events.jsonl"))
        crit = [sum(v[k] for L, v in c.items() if L in CRITICAL) for k in (0, 1)]
        other = [sum(v[k] for L, v in c.items() if L not in CRITICAL) for k in (0, 1)]
        for dx, (n, h), color, lab in ((-w / 2 - 0.01, crit, ORANGE, "after a stimulus aiming at a 628 / 756 / 884-byte line"),
                                       (w / 2 + 0.01, other, BLUE, "after any other target length")):  # fmt: skip
            rate = 100 * h / n if n else 0
            ax.bar(i + dx, max(rate, 0.8), w, color=color, label=lab if i == 0 else None, zorder=2)
            ax.text(i + dx, max(rate, 0.8) + 2.5, f"{h}/{n}", ha="center", va="bottom", fontsize=9, color=MUTED)
    ax.set_xticks(range(len(RUNS)), [r[1] for r in RUNS], fontsize=9)
    ax.set_ylim(0, 118)
    ax.set_ylabel("next upload hung (%)", fontsize=9.5, color=MUTED)
    ax.set_title("Exact-length tests on board I: the hang follows the result-line length", fontsize=10.5,
                 loc="left", color=TEXT)  # fmt: skip
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "hang_by_length.png"))
    print("wrote hang_by_length.png")


if __name__ == "__main__":
    main()
