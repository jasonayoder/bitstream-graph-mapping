"""Figure for this result: share of uploads that hung right after a critical-length result line (628/756/884 bytes),
per firmware, before and after the USB output fix. Counts are from the event logs in this folder and in
results/2026-12-11_hang_rootcause (tone3). Run: python results/2026-12-12_usb_fix_all_firmwares/make_figure.py"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
# (firmware state, unfixed hangs/uploads, fixed hangs/uploads)
DATA = [
    ("tone state\n(tone3 → tone4)", (8, 8), (0, 46)),  # fixed: tone4s 26 + tone4 14 + tone4 in txsafe image 6
    ("stream state\n(stream2 → stream3)", (4, 4), (0, 15)),
]
BLUE, ORANGE = "#2a78d6", "#eb6834"  # categorical slots 1 and 2 (dataviz reference palette)

fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=150)
w = 0.34
for i, (_name, (hu, nu), (hf, nf)) in enumerate(DATA):
    for dx, (h, n), color, label in ((-w / 2 - 0.01, (hu, nu), BLUE, "before the fix"),
                                     (w / 2 + 0.01, (hf, nf), ORANGE, "after the fix")):  # fmt: skip
        rate = 100 * h / n
        ax.bar(i + dx, max(rate, 0.6), w, color=color, label=label if i == 0 else None, zorder=2)
        ax.text(i + dx, max(rate, 0.6) + 2.5, f"{h}/{n}", ha="center", va="bottom", fontsize=10, color="#333333")
ax.set_xticks(range(len(DATA)), [d[0] for d in DATA], fontsize=10)
ax.set_ylim(0, 115)
ax.set_ylabel("uploads that hung (%)", fontsize=10, color="#333333")
ax.set_title("Hang right after a 628 / 756 / 884-byte result line", fontsize=11, loc="left", color="#111111")
ax.grid(axis="y", color="#e6e6e6", linewidth=0.8, zorder=0)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors="#555555")
ax.legend(frameon=False, fontsize=9, loc="upper right")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "hang_rate_before_after.png"))
print("wrote hang_rate_before_after.png")
