#!/usr/bin/env python3
"""Processing capacity by order for a binary-input reservoir: which parities of recent input bits can a linear
readout compute? (no board needed)

    .venv312/bin/python pulse_decay/analyze_xwalsh.py <results folder> <name> <trials folder> [<trials folder> ...]

Why (WORKLOG item 27): single tasks (XOR of these two bits, parity of those three) depend on luck — whether the
reservoir happens to contain that combination. For a binary input there is a complete yardstick: every function of
the last ``SPAN`` bits is a weighted sum of the parities of the subsets of those bits (the Walsh functions), and
these are uncorrelated for a random input. So the squared correlation r² with which each subset's parity can be
read out, summed over the subsets, is the reservoir's **information processing capacity** (Dambre et al., "Information
processing capacity of dynamical systems", Sci. Rep. 2, 514, 2012, specialised to binary input). Order 1 (single
bits) is the usual memory capacity; orders 2, 3, 4 measure nonlinear processing.

Per trials folder (``xres.py stream``): a ridge readout of all captured signals, fitted on 60 % of the sequences,
tested on the other 40 %; all subsets of up to ``MAXDEG`` of the last ``SPAN`` bits. Two readouts: **strict** — the
present sample only, as in the usual definition (all memory must be in the reservoir) — and **windowed** — the last
``WIN`` samples, as Haynes et al. read their reservoir (the window itself then supplies some memory: a signal that
shows one combination of bits shows the same combination of earlier bits one sample earlier). A
subset's capacity is counted only above ``FLOOR`` (r² of a useless readout is not exactly 0). Writes ``<name>.md``
and ``<name>.png`` (capacity by order, one group of bars per trials folder)."""

from __future__ import annotations

import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rdesign  # noqa: E402

SPAN, MAXDEG, WIN, RIDGE, FLOOR = 8, 4, 6, 1e-1, 0.02


def load(src: str, win: int, span: int) -> tuple[str, np.ndarray, np.ndarray]:
    """(variant, readout inputs, input bits) of a trials folder: per distinct sequence and position the last ``win``
    samples of every captured signal (sequences × positions × features), and the sequences' bits."""
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl")) if '"stream"' in x]
    lag = 2  # the node's sample that shows input step 0 (all designs)
    first = {}
    for r in R:
        first.setdefault(r["word"], r)
    words = list(first)
    u = np.array([[int(c) for c in w] for w in words])
    X = np.array([[[int(c) for c in first[w]["x"][j]] for j in range(len(first[w]["x"]))] for w in words])
    pos = np.arange(span, u.shape[1])
    f = np.concatenate([X[:, :, pos + lag - d] for d in range(win)], axis=1).transpose(0, 2, 1)
    return R[0]["variant"], f, u


def targets(u: np.ndarray, span: int, maxdeg: int) -> tuple[list, np.ndarray]:
    """(subsets, their parities per sequence and position): all subsets of up to ``maxdeg`` of the last ``span``
    bits."""
    pos = np.arange(span, u.shape[1])
    subsets = [c for k in range(1, maxdeg + 1) for c in itertools.combinations(range(span), k)]
    back = [np.roll(u, k, axis=1)[:, pos] for k in range(span)]
    return subsets, np.stack([np.bitwise_xor.reduce([back[k] for k in c]) for c in subsets], axis=2).astype(float)


def fit(f: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Ridge readout weights (with a constant) for all targets at once."""
    a = np.hstack([f.reshape(-1, f.shape[2]), np.ones((f.shape[0] * f.shape[1], 1))])
    return np.linalg.solve(a.T @ a + RIDGE * np.eye(a.shape[1]), a.T @ y.reshape(-1, y.shape[2]))


def judge(weights: np.ndarray, f: np.ndarray, y: np.ndarray, subsets: list) -> tuple[dict, dict, dict]:
    """({order: (subsets, capacity, subsets read out with at least 90 % correct)}, {subset: r²}, {subset: share
    correct}) of a readout on the given data."""
    p = np.hstack([f.reshape(-1, f.shape[2]), np.ones((f.shape[0] * f.shape[1], 1))]) @ weights
    yt = y.reshape(-1, y.shape[2])
    r2, acc = {}, {}
    for i, c in enumerate(subsets):
        sd = p[:, i].std()
        r2[c] = 0.0 if sd == 0 or yt[:, i].std() == 0 else float(np.corrcoef(p[:, i], yt[:, i])[0, 1] ** 2)
        acc[c] = float(np.mean((p[:, i] > 0.5) == (yt[:, i] > 0.5)))
    orders = sorted({len(c) for c in subsets})
    by = {k: (sum(len(c) == k for c in subsets), sum(r2[c] for c in subsets if len(c) == k and r2[c] > FLOOR),
              sum(acc[c] >= 0.9 for c in subsets if len(c) == k)) for k in orders}  # fmt: skip
    return by, r2, acc


def capacity(src: str, win: int | None = None, span: int = SPAN, maxdeg: int = MAXDEG) -> tuple[str, dict, dict]:
    """(variant, {order: (subsets, capacity, subsets read out with at least 90 % correct)}, {subset: r²}): the
    readout is fitted on the first 60 % of the folder's sequences and judged on the rest."""
    v, f, u = load(src, win or WIN, span)
    subsets, y = targets(u, span, maxdeg)
    ntr = int(0.6 * len(f))
    by, r2, _ = judge(fit(f[:ntr], y[:ntr]), f[ntr:], y[ntr:], subsets)
    return v, by, r2


def capacity_fixed(train: str, test: str, win: int = 1, span: int = SPAN, maxdeg: int = MAXDEG) -> tuple[dict, dict]:
    """The same with a readout fitted on ALL of folder ``train`` and judged on ALL of folder ``test`` — another
    measurement of the same network (later, or on another board): does a trained readout stay valid?"""
    _, f, u = load(train, win, span)
    subsets, y = targets(u, span, maxdeg)
    weights = fit(f, y)
    _, f2, u2 = load(test, win, span)
    by, r2, _ = judge(weights, f2, targets(u2, span, maxdeg)[1], subsets)
    return by, r2


def main() -> int:
    """Analyse every trials folder, write <name>.md and <name>.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out, name, folders = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    L = ["# Processing capacity by order (parities of subsets of the last 8 input bits)", "",
         "Linear readout of all captured signals, tested on unseen sequences. Per order: capacity = sum of r² over "
         "the subsets (maximum: the number of subsets; in brackets how many subsets are read out with at least 90 % "
         f"correct). Strict = the present sample only; windowed = the last {WIN} samples.", ""]  # fmt: skip
    head = ["| Variant | Signals | Order 1 (of 8) | Order 2 (of 28) | Order 3 (of 56) | Order 4 (of 70) | "
            "Total (of 162) |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    col = ["#2A78D6", "#EB6834", "#1B9E77", "#8E5BD1"]
    fig, axes = plt.subplots(1, 2, figsize=(3 + 1.5 * len(folders), 4.6), dpi=150, sharey=True)
    for ax, (title, win) in zip(
        axes, (("strict readout (present sample)", 1), (f"windowed readout ({WIN} samples)", WIN))
    ):
        L += [f"## {title.capitalize()}", "", *head]
        for i, src in enumerate(folders):
            v, by, _ = capacity(src, win)
            L.append(f"| {v} ({os.path.basename(src.rstrip('/'))}) | {len(rdesign.signals(v))} | "
                     + " | ".join(f"{by[k][1]:.1f} ({by[k][2]})" for k in by)
                     + f" | {sum(b[1] for b in by.values()):.1f} |")  # fmt: skip
            bottom = 0.0
            for k in by:
                ax.bar(i, by[k][1], bottom=bottom, color=col[k - 1], width=0.7, edgecolor="white", linewidth=2,
                       label=f"order {k}" if i == 0 else None)  # fmt: skip
                if by[k][1] > 2.5:
                    ax.text(i, bottom + by[k][1] / 2, f"{by[k][1]:.0f}", ha="center", va="center", color="white",
                            fontsize=9)  # fmt: skip
                bottom += by[k][1]
            ax.text(i, bottom + 0.5, f"{bottom:.0f}", ha="center", fontsize=9)
        L.append("")
        ax.set_xticks(range(len(folders)), [capacity_label(s) for s in folders], fontsize=9)
        ax.set_title(f"Processing capacity by order: {title}", loc="left", fontsize=10)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("capacity (sum of r² over subset parities)")
    axes[0].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def capacity_label(src: str) -> str:
    """The variant name of a trials folder (its folder name up to the first underscore)."""
    return os.path.basename(src.rstrip("/")).split("_")[0]


if __name__ == "__main__":
    sys.exit(main())
