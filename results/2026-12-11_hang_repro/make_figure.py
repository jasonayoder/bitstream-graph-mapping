"""Figure for this result: in the 600-evaluation replay (board I, tone3 firmware), how often the upload AFTER each
kind of circuit hung. Counts from replay.events.jsonl with the rule of tools/debugging/hang_repro.py report (a worker
restart breaks the chain of predecessors). Run: python results/2026-12-11_hang_repro/make_figure.py"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = {"rank391": "rank 391\n(glitchy, mostly high)", "rank253": "rank 253\n(glitchy, mostly high)",
          "rank203": "rank 203\n(glitchy control)", "rank108": "rank 108\n(steady 10 MHz)",
          "const0": "constant 0", "const1": "constant 1"}  # fmt: skip
BLUE, TEXT, MUTED = "#2a78d6", "#111111", "#555555"


def main():
    """Count next-upload hangs per preceding circuit and draw one bar each."""
    after, prev = {}, None
    for line in open(os.path.join(HERE, "replay.events.jsonl")):
        e = json.loads(line)
        if e.get("event") in ("worker_restart", "session"):
            prev = None
        if e.get("event") != "eval":
            continue
        if prev is not None:
            d = after.setdefault(prev, [0, 0])
            d[0] += 1
            d[1] += e["status"] == "HANG"
        prev = e["names"][-1] if e["status"] == "ok" else None
    keys = [k for k in LABELS if k in after]
    fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=150)
    for i, k in enumerate(keys):
        n, h = after[k]
        rate = 100 * h / n
        ax.bar(i, max(rate, 0.08), 0.6, color=BLUE, zorder=2)
        ax.text(i, max(rate, 0.08) + 0.12, f"{h}/{n}", ha="center", va="bottom", fontsize=9, color=MUTED)
    ax.set_xticks(range(len(keys)), [LABELS[k] for k in keys], fontsize=8.5)
    ax.set_ylim(0, 4.2)
    ax.set_ylabel("next upload hung (%)", fontsize=9.5, color=MUTED)
    ax.set_title("Replay of the hang protocol (600 evaluations): hangs on the upload after each circuit",
                 fontsize=10.5, loc="left", color=TEXT)  # fmt: skip
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "replay_hangs.png"))
    print("wrote replay_hangs.png", {k: after[k] for k in keys})


if __name__ == "__main__":
    main()
