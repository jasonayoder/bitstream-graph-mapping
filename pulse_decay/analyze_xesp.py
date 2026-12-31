#!/usr/bin/env python3
"""Analyse the echo-state test of the XOR time-delay reservoirs (no board needed).

    .venv312/bin/python pulse_decay/analyze_xesp.py <trials folder> <results folder> <name>

Why (WORKLOG item 26): the echo state property says that a reservoir's state depends on its recent input only — two
runs whose inputs differed in the past but have been the same for a while must end up in the same state. ``xres.py
esp`` runs pairs of input sequences with different first halves and the same second half (a, b), and the first of
each pair twice (a, a2). Per reservoir and sample this script compares, over all pairs and captured signals:

- **different past:** the share of signal values that differ between a and b;
- **same input:** the share that differ between a and a2 (the reservoir's own noise — the floor).

If the reservoir has the property, "different past" falls to the floor after the inputs have become the same; the
time that takes is its forgetting time. If it stays above, the reservoir remembers its past for ever (or is chaotic:
then the floor itself is high). Writes ``<name>.md`` and ``<name>.png``."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design4  # noqa: E402
from analyze_xstream import LAG  # noqa: E402
from frames4 import T_SAMPLE_NS  # noqa: E402


def main() -> int:
    """Read the trials, write <name>.md and <name>.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out, name = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl")) if '"esp"' in x]
    v = R[0]["variant"]
    res, s, _ = design4.VARIANTS[v]
    sig = design4.signals(v)
    half = design4.word_bits(v) // 2
    runs = {(r["pair"], r["role"]): np.array([[int(c) for c in x] for x in r["x"]]) for r in R}
    pairs = sorted({p for p, _ in runs})
    same_from = half + LAG  # the first sample that carries the first common input bit
    t = (np.arange(s) - same_from) * T_SAMPLE_NS
    L = [f"# Echo-state test, variant {v}, board {R[0]['board']}: {len(pairs)} pairs of sequences", "",
         f"The two inputs of a pair differ in their first {half} bits and are the same in the last {half}. Time 0 = "
         "the first common bit reaches the node. Shares of signal values that differ, averaged over the pairs and "
         "the reservoir's captured signals.", "",
         "| Reservoir (elements; buffer pairs) | Different past: before the inputs agree | 0–100 ns after | "
         "100–300 ns | 300–600 ns | Same input (floor), 300–600 ns | Back at the floor after |",
         "|---|---|---|---|---|---|---|"]  # fmt: skip
    fig, ax = plt.subplots(1, len(res), figsize=(5.2 * len(res), 4.4), dpi=150, squeeze=False)
    for r, c in enumerate(res):
        cols = [i for i, (q, _, _) in enumerate(sig) if q == r]
        diff = np.mean([np.mean(runs[(p, "a")][cols] != runs[(p, "b")][cols], axis=0) for p in pairs], axis=0)
        floor = np.mean([np.mean(runs[(p, "a")][cols] != runs[(p, "a2")][cols], axis=0) for p in pairs], axis=0)
        win = lambda x, lo, hi: x[(t >= lo) & (t < hi)].mean()  # noqa: E731
        sm = lambda x: np.convolve(x, np.ones(4) / 4, mode="same")  # noqa: E731
        back = next((t[i] for i in range(same_from, s - 2) if sm(diff)[i] <= sm(floor)[i] + 0.02), None)
        L.append(f"| {r}: {c[0]}, {c[1]}; {c[2]}, {c[3]} | {win(diff, -400, 0):.1%} | {win(diff, 0, 100):.1%} | "
                 f"{win(diff, 100, 300):.1%} | {win(diff, 300, 600):.1%} | {win(floor, 300, 600):.1%} | "
                 + (f"{back:.0f} ns" if back is not None else "never (within the record)") + " |")  # fmt: skip
        a = ax[0, r]
        a.plot(t, 100 * diff, color="#EB6834", lw=1.8, label="different past, same input since 0")
        a.plot(t, 100 * floor, color="#14213D", lw=1.8, label="same input throughout (floor)")
        a.axvline(0, color="#9AA3B2", lw=1)
        a.axvline(half * T_SAMPLE_NS, color="#9AA3B2", lw=1, ls="--")
        a.set_ylim(-2, 60)
        a.set_title(f"Reservoir {r} ({c[0]}, {c[1]} elements; {c[2]}, {c[3]} buffer pairs)\n"
                    "signal values that differ (%)",
                    loc="left", fontsize=10)  # fmt: skip
        a.set_xlabel("ns since the inputs became the same (dashed: the input ends)")
        a.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
        if r == 0:
            a.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
