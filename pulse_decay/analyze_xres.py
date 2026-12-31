#!/usr/bin/env python3
"""Analyse trials of the XOR time-delay reservoirs: the measurements of Haynes et al. 2015 (no board needed).

    .venv312/bin/python pulse_decay/analyze_xres.py <trials folder> <results folder> <name>

Why (WORKLOG item 26): turns ``trials.jsonl`` of ``xres.py`` into the paper's two results, per reservoir:

- **Consistency window (the paper's Fig. 3).** The Boolean distance between two responses = the share of samples in
  a window of ``TAU`` samples (about 100 ns, as in the paper) in which they differ. ``d_same(t)``: between repeats of
  the same word; ``d_diff(t)``: between different words. The window ends where ``d_same`` has risen to
  ``CONVERGED`` × ``d_diff`` — from there on a response says nothing about its word.
- **Word classification (the paper's Eq. 2 and Fig. 5).** For every start time, one linear classifier per word on
  ``W`` consecutive samples of the node's output (target +1 for its word, −1 for the others; least squares with a
  small ridge); a trial is classified as the word whose classifier scores highest. Trained on half of the repeats,
  tested on the other half. Reported: the error rate against the start time, and how long it stays below 10 %
  after the word has ended. Also with all captured signals of the reservoir (finer time resolution).

Writes ``<name>.md`` and ``<name>.png``."""

from __future__ import annotations

import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rdesign  # noqa: E402
from frames4 import T_SAMPLE_NS  # noqa: E402

TAU, CONVERGED, W, RIDGE = 5, 0.9, 24, 1e-2


def word_end(bits: int) -> int:
    """The sample index from which the input is 0 again (data bits at samples 2 …, then the header bit)."""
    return bits + 3


def distances(X: dict) -> tuple[np.ndarray, np.ndarray]:
    """(d_same, d_diff) per window start, from {word: trials × samples [× signals]} (signals are averaged). Exact
    means over all pairs of trials."""
    X = {w: x.reshape(x.shape[0], x.shape[1], -1) for w, x in X.items()}
    avg = lambda a: a.mean(axis=1)  # noqa: E731  (over the signals)
    p = {w: x.mean(0) for w, x in X.items()}
    n = {w: len(x) for w, x in X.items()}
    same = avg(np.mean([2 * p[w] * (1 - p[w]) * n[w] / (n[w] - 1) for w in X], axis=0))
    diff = avg(np.mean([p[a] * (1 - p[b]) + p[b] * (1 - p[a]) for a, b in itertools.combinations(X, 2)], axis=0))
    k = np.ones(TAU) / TAU
    return np.convolve(same, k, mode="valid"), np.convolve(diff, k, mode="valid")


def classify(X: dict, w: int = W) -> np.ndarray:
    """Error rate per start sample: X = {word: trials × samples × signals}; even trials train, odd trials test."""
    words = sorted(X)
    s = next(iter(X.values())).shape[1]
    err = []
    for t in range(s - w + 1):
        tr = np.vstack([X[k][0::2, t : t + w].reshape(len(X[k][0::2]), -1) for k in words])
        te = np.vstack([X[k][1::2, t : t + w].reshape(len(X[k][1::2]), -1) for k in words])
        ytr = np.concatenate([np.full(len(X[k][0::2]), i) for i, k in enumerate(words)])
        yte = np.concatenate([np.full(len(X[k][1::2]), i) for i, k in enumerate(words)])
        a = np.hstack([tr, np.ones((len(tr), 1))])
        tgt = np.where(ytr[:, None] == np.arange(len(words))[None, :], 1.0, -1.0)
        wts = np.linalg.solve(a.T @ a + RIDGE * np.eye(a.shape[1]), a.T @ tgt)
        pred = np.argmax(np.hstack([te, np.ones((len(te), 1))]) @ wts, axis=1)
        err.append(np.mean(pred != yte))
    return np.array(err)


def main() -> int:
    """Read the trials, write <name>.md and <name>.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out, name = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl"))]
    v = R[0]["variant"]
    res, s = rdesign.labels(v), rdesign.samples(v)
    sig = rdesign.signals(v)
    words = sorted({r["word"] for r in R})
    chance = 1 - 1 / len(words)
    wend = word_end(R[0]["bits"])
    ns = lambda i: (i - 1) * T_SAMPLE_NS  # noqa: E731  (sample index -> ns after the first word bit)
    L = [f"# XOR time-delay reservoirs, variant {v}, board {R[0]['board']}: {len(words)} words of {R[0]['bits']} bits, "
         f"{len(R) // len(words)} trials each", "",
         f"One sample = {T_SAMPLE_NS:.1f} ns. The word (with its header bit) ends at sample {wend} "
         f"({ns(wend):.0f} ns). Distance window {TAU} samples; classifier window {W} samples "
         f"({W * T_SAMPLE_NS:.0f} ns); chance error {chance:.0%}.", "",
         "| Reservoir (elements line 1, line 2; buffer pairs) | Share of 1s | d_same in the first window | "
         "Consistency window | Error < 10 % until (node only) | (all signals) | Lowest error late: at 1 µs, 2 µs |",
         "|---|---|---|---|---|---|---|"]  # fmt: skip
    ncol = len(res) if len(res) <= 4 else 1
    fig, ax = plt.subplots(2, ncol, figsize=(max(6.5, 4.4 * ncol), 7.6), dpi=150, squeeze=False)
    groups = [(cfg, [i for i, (rr, _, _) in enumerate(sig) if rr == r]) for r, cfg in enumerate(res)]
    if len(res) > 4:  # a network: one group of all its signals (its first signal is the input node's output)
        groups = [(f"all {len(res)} nodes of the network", list(range(len(sig))))]
    for r, (cfg, idx) in enumerate(groups):
        full = {w: np.array([[[int(t["x"][i][j]) for i in idx] for j in range(s)] for t in R if t["word"] == w])
                for w in words}  # fmt: skip
        node = {w: x[:, :, 0] for w, x in full.items()}
        same, diff = distances(node if len(res) <= 4 else full)
        conv = next((i for i in range(wend, len(same)) if same[i] >= CONVERGED * diff[i]), None)
        e1, e4 = classify({w: x[:, :, :1] for w, x in full.items()}), classify(full)

        def until(e):
            """ns after the word's end up to which the error of classifiers starting there stays below 10 %."""
            bad = next((i for i in range(wend, len(e)) if e[i] >= 0.1), len(e))
            return (bad - wend) * T_SAMPLE_NS

        at = lambda e, t_ns: e[min(len(e) - 1, int(round(t_ns / T_SAMPLE_NS)) + 1)]  # noqa: E731
        ones = np.mean([x.mean() for x in node.values()])
        L.append(f"| {cfg} | {ones:.0%} | {same[0]:.3f} | "
                 + (f"{ns(conv):.0f} ns" if conv is not None else f"> {ns(len(same)):.0f} ns")
                 + f" | {until(e1):.0f} ns | {until(e4):.0f} ns | {at(e4, 1000):.0%}, {at(e4, 2000):.0%} |"
                 )  # fmt: skip
        t = np.array([ns(i) for i in range(len(same))])
        a = ax[0, r]
        a.semilogy(t, np.maximum(same, 1e-4), color="#EB6834", lw=1.8, label="same word, repeats")
        a.semilogy(t, np.maximum(diff, 1e-4), color="#14213D", lw=1.8, label="different words")
        if conv is not None:
            a.axvline(ns(conv), color="#2A78D6", lw=1.2)
        a.set_ylim(8e-5, 1.2)
        a.set_title(f"{cfg}\nBoolean distance",
                    loc="left", fontsize=10)  # fmt: skip
        b = ax[1, r]
        te = np.array([ns(i) for i in range(len(e1))])
        b.plot(te, 100 * e1, color="#2A78D6", lw=1.8, label="node only")
        b.plot(te, 100 * e4, color="#1B9E77", lw=1.5, label=f"all {len(idx)} signals")
        b.axhline(100 * chance, color="#9AA3B2", lw=1, ls="--")
        b.axvline(ns(wend), color="#9AA3B2", lw=1)
        b.set_ylim(-2, 100)
        b.set_title("Word error rate (%) of classifiers starting at this time", loc="left", fontsize=10)
        b.set_xlabel("ns after the first word bit")
        if r == 0:
            a.legend(frameon=False, fontsize=9, loc="lower right")
            b.legend(frameon=False, fontsize=9, loc="center right")
        for q in (a, b):
            q.grid(axis="y", color="#E3E6EB", lw=0.8)
            for sp in ("top", "right"):
                q.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
